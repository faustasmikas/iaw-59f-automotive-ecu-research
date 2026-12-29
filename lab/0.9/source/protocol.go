// Only the fixed read-only diagnostic requests in allowed() can be sent. There is no arbitrary message API.
package main

import (
	"bytes"
	"errors"
	"fmt"
	"regexp"
	"strings"
	"time"
	"unicode"
)

type Device struct{ Port, Name, USB string }
type line interface {
	Send([]byte) error
	Receive([]byte) (int, error)
	Break(bool) error
	Clear() error
	Close() error
}
type Result struct {
	Time, Port, Stage, Error, Part, Hardware, Software, Family, Text string
	IDSize                                                           int
	HardwareVersion, SoftwareVersion, ISO, ProgrammingDate           string
	Trace                                                            []string
	idRecord                                                         []byte // Exact record, including padding. Never taken from an imported summary.
}

func sum(b []byte) byte {
	var s byte
	for _, v := range b {
		s += v
	}
	return s
}
func frame(to, from byte, body ...byte) []byte {
	a := []byte{0x80 | byte(len(body)), to, from}
	a = append(a, body...)
	return append(a, sum(a))
}
func start() []byte    { return frame(0x10, 0xf1, 0x81) }
func identify() []byte { return frame(0x10, 0xf1, 0x21, 0x80) }
func withoutEcho(data, tx []byte) []byte {
	if isStart(tx) {
		data = bytes.TrimLeft(data, "\x00")
	}
	if bytes.HasPrefix(data, tx) {
		return data[len(tx):]
	}
	return data
}
func parse(rx, tx []byte) ([]byte, error) {
	if !allowed(tx) {
		return nil, errors.New("Unsupported operation")
	}
	b := withoutEcho(rx, tx)
	if len(b) < 3 || bytes.HasPrefix(tx, b) {
		return nil, nil
	}
	if b[0]&0xc0 != 0x80 || b[1] != 0xf1 || b[2] != 0x10 {
		return nil, errors.New("Unexpected response header or address")
	}
	n, i := int(b[0]&63), 3
	if n == 0 {
		if len(b) < 4 {
			return nil, nil
		}
		n = int(b[3])
		i = 4
		if n == 0 {
			return nil, errors.New("Empty response")
		}
	}
	if len(b) < i+n+1 {
		return nil, nil
	}
	if len(b) != i+n+1 {
		return nil, errors.New("Additional bytes after response")
	}
	if sum(b[:i+n]) != b[i+n] {
		return nil, errors.New("Response checksum mismatch")
	}
	p := b[i : i+n]
	if p[0] == 0x7f {
		if len(p) != 3 || p[1] != tx[3] {
			return nil, errors.New("Unexpected negative response")
		}
		return nil, refusal(p[2])
	}
	if isStart(tx) {
		if len(p) != 3 || p[0] != 0xc1 {
			return nil, errors.New("Expected a StartCommunication acknowledgement")
		}
	} else if isFlashRead(tx) {
		if p[0] != 0x63 || len(p) != 1+int(tx[7]) {
			return nil, fmt.Errorf("Expected 63 and %d data bytes. Received service %02X with %d data bytes", tx[7], p[0], len(p)-1)
		}
	} else if bytes.Equal(tx, faultQuery()) {
		if _, err := faultList(p); err != nil {
			return nil, err
		}
	} else if tx[0] == 0xc2 {
		pid := tx[4]
		if len(p) != 2+pidSize(pid) || p[0] != 0x41 || p[1] != pid {
			return nil, fmt.Errorf("Unexpected Mode 01 reply for PID %02X", pid)
		}
	} else if len(p) != 63 || p[0] != 0x61 || p[1] != 0x80 {
		return nil, errors.New("Unexpected ID format. This trial expects 61 record bytes after 61 80")
	}
	return p, nil
}
func ascii(b []byte) string {
	for _, c := range b {
		if c < 32 || c > 126 {
			return ""
		}
	}
	x := strings.TrimSpace(string(b))
	if !strings.ContainsFunc(x, func(r rune) bool { return unicode.IsLetter(r) || unicode.IsDigit(r) }) {
		return ""
	}
	return x
}
func decode(r *Result, p []byte) {
	b := p[2:]
	r.idRecord = bytes.Clone(b)
	r.IDSize = len(b)
	r.Part = ascii(b[:11])
	// Do not infer the hardware number from a file name or a software version.
	if hw := ascii(b[11:22]); regexp.MustCompile(`^IAW[0-9A-Z]{3}HW[0-9]{3}$`).MatchString(hw) {
		r.Hardware = hw
	}
	r.HardwareVersion = fmt.Sprintf("%02X", b[22])
	r.Software = ascii(b[23:34])
	r.SoftwareVersion = fmt.Sprintf("%X", b[34:36])
	r.ISO = fmt.Sprintf("% X", b[42:47])
	r.ProgrammingDate = programmingDate(b[58:61])
	r.Family = ascii(b[36:42])
	r.Text = strings.Join(strings.FieldsFunc(string(b), func(c rune) bool { return c < 32 || c > 126 }), " | ")
}
func exchange(s line, tx []byte, r *Result) ([]byte, error) {
	if !allowed(tx) {
		return nil, errors.New("Unsupported operation")
	}
	if e := s.Send(tx); e != nil {
		return nil, e
	}
	r.Trace = append(r.Trace, fmt.Sprintf("TX  % X", tx))
	began := time.Now()
	end := began.Add(950 * time.Millisecond)
	memory, waiting := isFlashRead(tx), false
	var all []byte
	defer func() { r.Trace = append(r.Trace, fmt.Sprintf("RX  % X", all)) }()
	pending := make([]byte, 280)
	for time.Now().Before(end) {
		n, e := s.Receive(pending)
		if e != nil {
			return nil, e
		}
		if n == 0 {
			time.Sleep(time.Millisecond)
			continue
		}
		all = append(all, pending[:n]...)
		if len(all) > 290 {
			return nil, errors.New("Too much data for a single response")
		}
		input := all
		if memory {
			// A pending reply and the result can be split across reads or
			// coalesced by the adapter. Never retransmit the request.
			input, waiting, e = afterPending(all, tx)
			if e != nil {
				return nil, e
			}
			if waiting {
				end = began.Add(5 * time.Second)
			}
		}
		p, e := parse(input, tx)
		if e != nil || p != nil {
			return p, e
		}
	}
	if waiting {
		return nil, errors.New("ECU reported response pending (78). No complete final reply within five seconds")
	}
	if bytes.Equal(bytes.TrimLeft(all, "\x00"), tx) {
		return nil, errors.New("Cable echo only. No ECU response")
	}
	if len(withoutEcho(all, tx)) > 0 {
		return nil, errors.New("Incomplete response")
	}
	return nil, errors.New("No ECU response. Check the setup and protocol compatibility")
}
func fastWake(s line, r *Result, sleep func(time.Duration)) error {
	r.Stage = "Fast initialization"
	sleep(400 * time.Millisecond)
	if e := s.Clear(); e != nil {
		return e
	}
	if e := s.Break(true); e != nil {
		return e
	}
	sleep(25 * time.Millisecond)
	if e := s.Break(false); e != nil {
		return e
	}
	sleep(25 * time.Millisecond)
	if e := s.Clear(); e != nil {
		return e
	}
	return nil
}
func initialize(s line, r *Result, hello []byte, sleep func(time.Duration)) error {
	if err := fastWake(s, r, sleep); err != nil {
		return err
	}
	r.Stage = "Start communication"
	if _, e := exchange(s, hello, r); e != nil {
		return e
	}
	return nil
}
func trial(s line, r *Result, sleep func(time.Duration)) error {
	if e := initialize(s, r, start(), sleep); e != nil {
		return e
	}
	sleep(60 * time.Millisecond)
	r.Stage = "Read identification"
	p, e := exchange(s, identify(), r)
	if e != nil {
		return e
	}
	decode(r, p)
	r.Stage = "Identification response"
	return nil
}
func newResult(name string) *Result {
	return &Result{Time: time.Now().UTC().Format(time.RFC3339), Port: name, Stage: "Open serial port"}
}
func run(name string) *Result {
	r := newResult(name)
	s, e := openPort(name)
	if e == nil {
		defer s.Close()
		e = trial(s, r, time.Sleep)
	}
	if e != nil {
		r.Error = e.Error()
	}
	return r
}
