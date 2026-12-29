package main

// Browser and console share this single-session link check. It uses Lab's
// normal K-Line initialization, parser, timeouts and ID request. Only the
// small report below leaves the function. Raw records stay in memory.
import (
	"bytes"
	"errors"
	"fmt"
	"runtime"
	"slices"
	"syscall"
	"time"
)

const linkTool = "59F Lab 0.8.1"
const targetLabel = "Fiat 55181132 / IAW59FHW303 / 59FM3 / 18080MZ"

type linkReport struct {
	Tool, Target                string
	Ports                       []string
	Port, Status, Stage, Result string
	OSCode                      uint32 `json:",omitempty"`
	MatchingIDs                 int
	Exchanges                   []linkStep
}

type linkStep struct {
	Action        string
	RxBytes       int
	Echo          bool
	ReplyBytes    int
	ChecksumValid bool
	ElapsedMs     int64
	Outcome       string
}

// Even if another part of Lab adds requests, this mode can send only the
// physical start and at most three physical ID requests, in that order.
type checkLine struct {
	line
	sent    int
	began   time.Time
	tx, rx  []byte
	ioError string
}

func (l *checkLine) Send(tx []byte) error {
	want := identify()
	if l.sent == 0 {
		want = start()
	}
	if l.sent >= 4 || !bytes.Equal(tx, want) {
		return errors.New("Unexpected connection test request")
	}
	l.sent++
	l.tx, l.rx, l.began = bytes.Clone(tx), nil, time.Now()
	if err := l.line.Send(tx); err != nil {
		l.ioError = "Serial send failed"
		return err
	}
	return nil
}
func (l *checkLine) Receive(buf []byte) (int, error) {
	n, err := l.line.Receive(buf)
	if err != nil {
		l.ioError = "Serial receive failed"
		return n, err
	}
	l.rx = append(l.rx, buf[:n]...)
	return n, nil
}

func (r *linkReport) fail(message string, err error) {
	r.Status, r.Result = "STOPPED", message
	var code syscall.Errno
	if errors.As(err, &code) {
		r.OSCode = uint32(code)
		if runtime.GOOS == "windows" && r.Stage == "Open port" {
			switch r.OSCode {
			case 5, 32:
				r.Result = "Port busy or access denied. Close other diagnostic programs."
			case 2, 3, 1167:
				r.Result = "Port unavailable. Check that the adapter is still connected."
			case 87:
				r.Result = "Windows rejected a serial setting. Check the FTDI driver."
			}
		}
	}
}

// A valid negative response can have a valid checksum. Echoes alone, truncated
// replies and corrupt packets cannot establish communication.
func (l *checkLine) record(r *linkReport, err error) bool {
	if l.tx == nil {
		r.fail("Could not initialize the K-Line port", err)
		return false
	}
	rx := l.rx
	if l.sent == 1 {
		rx = bytes.TrimLeft(rx, "\x00")
	}
	reply := withoutEcho(l.rx, l.tx)
	step := linkStep{Action: r.Stage, RxBytes: len(l.rx), Echo: bytes.HasPrefix(rx, l.tx),
		ReplyBytes: len(reply), ElapsedMs: time.Since(l.began).Milliseconds(), Outcome: "OK"}
	if len(reply) >= 5 && reply[0]&0xc0 == 0x80 && reply[1] == 0xf1 && reply[2] == 0x10 {
		size := int(reply[0]&63) + 4
		if size == 4 {
			size = int(reply[3]) + 5
		}
		step.ChecksumValid = len(reply) == size && sum(reply[:len(reply)-1]) == reply[len(reply)-1]
	}
	if err != nil {
		// I/O failures may contain operating system details. Only return a
		// controlled summary for them. The protocol parser uses fixed messages.
		problem := l.ioError
		if problem == "" {
			problem = err.Error()
		}
		step.Outcome = problem
		r.fail(problem, err)
	}
	r.Exchanges = append(r.Exchanges, step)
	return err == nil
}

func measureLink(w line, r *linkReport, pause func(time.Duration)) {
	l := &checkLine{line: w}
	local := &Result{}
	err := initialize(l, local, start(), pause)
	r.Stage = local.Stage
	if !l.record(r, err) {
		return
	}
	var baseline []byte
	for i := 1; i <= 3; i++ {
		pause(60 * time.Millisecond)
		r.Stage = fmt.Sprintf("Read ID %d", i)
		body, e := exchange(l, identify(), local)
		if e == nil {
			id := body[2:] // parse already checked 61 80 and exactly 61 record bytes.
			switch {
			case i == 1 && !bytes.HasPrefix(id, targetRecord):
				e = errors.New("ECU identity differs from the target")
			case i == 1:
				baseline = bytes.Clone(id)
			case !bytes.Equal(id, baseline):
				e = errors.New("Identification bytes changed during the test")
			}
		}
		if !l.record(r, e) {
			return
		}
		r.MatchingIDs++
	}
	r.Stage, r.Status, r.Result = "Complete", "PASS", "Three identical 61-byte IDs matched the expected ECU profile"
}

func cablePorts(list []Device) []string {
	ports := []string{}
	for _, d := range list {
		if d.USB == "0403:6001" && validPort.MatchString(d.Port) && !slices.Contains(ports, d.Port) {
			ports = append(ports, d.Port)
		}
	}
	return ports
}

func newLink(list []Device) *linkReport {
	return &linkReport{Tool: linkTool, Target: targetLabel, Status: "STOPPED", Stage: "Find cable", Ports: cablePorts(list), Exchanges: []linkStep{}}
}

func (r *linkReport) run(port string, list []Device, open func(string) (line, error), pause func(time.Duration)) {
	r.Stage = "Confirm port"
	if !slices.Contains(r.Ports, port) || !slices.Contains(cablePorts(list), port) {
		r.Result = "Selected FTDI 0403:6001 serial port is unavailable"
		return
	}
	r.Port, r.Stage = port, "Open port"
	w, err := open(port)
	if err != nil {
		r.fail("Cannot open or set up port. Check the driver and close other serial clients.", err)
		return
	}
	measureLink(w, r, pause)
	if e := w.Close(); e != nil && r.Status == "PASS" {
		r.Stage = "Close port"
		r.fail("Could not close the serial port", e)
	}
}
