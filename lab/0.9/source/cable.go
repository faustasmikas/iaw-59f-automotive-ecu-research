package main

// Lab 0.8 tests a powered, isolated KKL. Fixed data only, no KWP or boot
// messages. An exact self-echo alone cannot establish the waveform on pin 7.
import (
	"bytes"
	"context"
	"slices"
	"time"
)

type echoPort interface {
	setupEcho(uint32) (uint32, error)
	Send([]byte) error
	Receive([]byte) (int, error)
	restore() error
	Close() error
}

type echoStep struct {
	Requested, Reported           uint32
	Sent, Received, MatchedPrefix int
	ElapsedMs                     int64
	Result                        string
}
type echoReport struct {
	Tool, Test, Status, Result, Mode string
	Steps                            []echoStep
	Restored, Closed                 bool
}

func openEcho(port string) (echoPort, error) {
	raw, err := openSettings(port)
	if err != nil {
		return nil, err
	}
	return raw.(*usbSettings), nil
}

func (s *usbSettings) Send(b []byte) error           { return s.port.Send(b) }
func (s *usbSettings) Receive(b []byte) (int, error) { return s.port.Receive(b) }

// A scope can use the first sixteen 0x55 characters as a continuous clock.
// The second group changes pulse widths and catches simple stuck/shifted echoes.
func echoPattern() []byte {
	return append(bytes.Repeat([]byte{0x55}, 16), 0x33, 0xcc, 0x55, 0xaa, 0x33, 0xcc, 0x55, 0xaa)
}

func tryEcho(ctx context.Context, p echoPort, rate uint32) (s echoStep) {
	s.Requested = rate
	var err error
	s.Reported, err = p.setupEcho(rate)
	if err != nil || s.Reported != rate {
		s.Result = "Rate setting failed or differs"
		return
	}
	// Never purge unsolicited input and then report a clean echo.
	var buf [64]byte
	read := func() int {
		n, e := p.Receive(buf[:])
		if e != nil {
			s.Result = "Serial receive failed"
			return -1
		}
		return n
	}
	deadline := time.Now().Add(45 * time.Millisecond)
	for time.Now().Before(deadline) {
		if ctx.Err() != nil {
			s.Result = "Cancelled"
			return
		}
		n := read()
		if n < 0 {
			return
		}
		if n != 0 {
			s.Received = n
			s.Result = "Unexpected data before pattern"
			return
		}
		time.Sleep(time.Millisecond)
	}
	if ctx.Err() != nil {
		s.Result = "Cancelled"
		return
	}
	want := echoPattern()
	begin := time.Now()
	defer func() { s.ElapsedMs = time.Since(begin).Milliseconds() }()
	if p.Send(want) != nil {
		s.Result = "Serial send incomplete"
		return
	}
	s.Sent = len(want)
	deadline = begin.Add(400 * time.Millisecond)
	for time.Now().Before(deadline) {
		if ctx.Err() != nil {
			s.Result = "Cancelled"
			return
		}
		n := read()
		if n < 0 {
			return
		}
		if n == 0 {
			time.Sleep(time.Millisecond)
			continue
		}
		s.Received += n
		for _, value := range buf[:n] {
			if s.MatchedPrefix >= len(want) {
				s.Result = "Extra bytes"
				return
			}
			if value != want[s.MatchedPrefix] {
				s.Result = "Echo differs"
				return
			}
			s.MatchedPrefix++
		}
		if s.MatchedPrefix == len(want) {
			deadline = time.Now().Add(50 * time.Millisecond)
		}
	}
	switch s.Received {
	case 0:
		s.Result = "No echo"
	case len(want):
		s.Result = "Exact echo"
	default:
		s.Result = "Short echo"
	}
	return
}

// Only the existing three rates and the original sweep are allowed.
// A single-rate run never sends the slower diagnostic burst first.
func echoRates(mode string) []uint32 {
	switch mode {
	case "all":
		return []uint32{10400, 38400, 62000}
	case "10400":
		return []uint32{10400}
	case "38400":
		return []uint32{38400}
	case "62000":
		return []uint32{62000}
	}
	return nil
}

func checkCable(ctx context.Context, port, mode string, list []Device, open func(string) (echoPort, error)) (r echoReport) {
	r = echoReport{Tool: linkTool, Test: "Powered KKL only · ECU and vehicle disconnected · local echo", Status: "STOPPED"}
	rates := echoRates(mode)
	if len(rates) == 0 {
		r.Result = "Unknown echo test mode"
		return
	}
	r.Mode = mode
	if !slices.Contains(cablePorts(list), port) || ctx.Err() != nil {
		r.Result = "Select a connected FTDI 0403:6001 port"
		return
	}
	p, err := open(port)
	if err != nil {
		r.Result = "Cannot open adapter or save settings. Close other serial tools."
		return
	}
	defer func() {
		r.Restored = p.restore() == nil
		r.Closed = p.Close() == nil
		if !r.Restored || !r.Closed {
			r.Status = "STOPPED"
			r.Result = "Restore or close failed. Disconnect external power and reconnect USB before further use."
		}
	}()
	for _, rate := range rates {
		step := tryEcho(ctx, p, rate)
		r.Steps = append(r.Steps, step)
		if step.Result != "Exact echo" {
			r.Result = "Stopped at the first discrepancy. Check power and the scope waveform. No ECU was tested."
			return
		}
	}
	r.Status = "PASS"
	r.Result = "Selected pattern test passed. Check pin 7 timing with a scope. No ECU or memory access tested."
	return
}
