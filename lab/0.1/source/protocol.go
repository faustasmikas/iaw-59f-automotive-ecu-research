// Fixed diagnostic identification only. There is no arbitrary message API.
package main

import (
	"bytes"
	"errors"
	"fmt"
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
	Time, Port, Stage, Error, Part, Software, Family, Text string
	IDSize                                                 int
	Trace                                                  []string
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
	if bytes.Equal(tx, start()) {
		data = bytes.TrimLeft(data, "\x00")
	}
	if bytes.HasPrefix(data, tx) {
		return data[len(tx):]
	}
	return data
}
func parse(rx, tx []byte) ([]byte, error) {
	if !bytes.Equal(tx, start()) && !bytes.Equal(tx, identify()) {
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
		if len(p) < 3 || p[1] != tx[3] {
			return nil, errors.New("Unexpected negative response")
		}
		return nil, fmt.Errorf("ECU declined the request (code %02X). Stopped", p[2])
	}
	if bytes.Equal(tx, start()) {
		if len(p) != 3 || p[0] != 0xc1 {
			return nil, errors.New("Expected a StartCommunication acknowledgement")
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
	r.IDSize = len(b)
	r.Part = ascii(b[:11])
	r.Software = ascii(b[23:33])
	r.Family = ascii(b[36:42])
	r.Text = strings.Join(strings.FieldsFunc(string(b), func(c rune) bool { return c < 32 || c > 126 }), " | ")
}
func exchange(s line, tx []byte, r *Result) ([]byte, error) {
	if !bytes.Equal(tx, start()) && !bytes.Equal(tx, identify()) {
		return nil, errors.New("Unsupported operation")
	}
	if e := s.Send(tx); e != nil {
		return nil, e
	}
	r.Trace = append(r.Trace, fmt.Sprintf("TX  % X", tx))
	end := time.Now().Add(950 * time.Millisecond)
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
		p, e := parse(all, tx)
		if e != nil || p != nil {
			return p, e
		}
	}
	if bytes.Equal(bytes.TrimLeft(all, "\x00"), tx) {
		return nil, errors.New("Cable echo only. No ECU response")
	}
	if len(withoutEcho(all, tx)) > 0 {
		return nil, errors.New("Incomplete response")
	}
	return nil, errors.New("No ECU response. Check the setup and protocol compatibility")
}
func trial(s line, r *Result, sleep func(time.Duration)) error {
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
	r.Stage = "Start communication"
	if _, e := exchange(s, start(), r); e != nil {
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

// A local stand-in for a cable. The bytes are synthetic and never access any serial device.
type demoLine struct {
	buf  []byte
	sent int
	echo bool
}

func (l *demoLine) Break(bool) error { return nil }
func (l *demoLine) Clear() error     { return nil }
func (l *demoLine) Close() error     { return nil }
func (l *demoLine) Send(b []byte) error {
	l.sent++
	if l.echo {
		l.buf = append(l.buf, b...)
	}
	switch {
	case l.sent == 1 && bytes.Equal(b, start()):
		l.buf = append(l.buf, frame(0xf1, 0x10, 0xc1, 0xef, 0x8f)...)
	case l.sent == 2 && bytes.Equal(b, identify()):
		id := bytes.Repeat([]byte{' '}, 61)
		copy(id, "71736339")
		copy(id[11:], "DEMOHW303")
		copy(id[23:], "18120MZ")
		copy(id[36:], "59FM3")
		copy(id[47:], "SIMULATION")
		l.buf = append(l.buf, frame(0xf1, 0x10, append([]byte{0x61, 0x80}, id...)...)...)
	default:
		return errors.New("Unexpected simulation request")
	}
	return nil
}
func (l *demoLine) Receive(b []byte) (int, error) {
	n := copy(b, l.buf[:min(4, len(l.buf))])
	l.buf = l.buf[n:]
	return n, nil
}
func demo() *Result {
	r := newResult("SIMULATION")
	if e := trial(&demoLine{echo: true}, r, func(time.Duration) {}); e != nil {
		r.Error = e.Error()
	}
	return r
}
