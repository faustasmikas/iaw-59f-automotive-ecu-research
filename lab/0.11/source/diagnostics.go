package main

import (
	"bytes"
	"context"
	"encoding/binary"
	"errors"
	"fmt"
	"time"
)

// All three bytes are packed decimal YY MM DD in the observed 1808 ID.
// Use 2000–2099 for this ECU generation. Reject blank and impossible dates.
func programmingDate(v []byte) string {
	if len(v) != 3 {
		return ""
	}
	date := fmt.Sprintf("20%02X-%02X-%02X", v[0], v[1], v[2])
	if _, err := time.Parse("2006-01-02", date); err != nil {
		return ""
	}
	return date
}

func faultQuery() []byte { return frame(0x10, 0xf1, 0x18, 0, 0xff, 0) }
func functional(body ...byte) []byte {
	b := frame(0x33, 0xf1, body...)
	b[0] |= 0x40
	b[len(b)-1] = sum(b[:len(b)-1])
	return b
}
func isStart(tx []byte) bool {
	return bytes.Equal(tx, start()) || bytes.Equal(tx, functional(0x81))
}
func allowed(tx []byte) bool {
	if isStart(tx) || bytes.Equal(tx, identify()) || bytes.Equal(tx, faultQuery()) || isFlashRead(tx) {
		return true
	}
	return len(tx) == 6 && pidSize(tx[4]) != 0 && bytes.Equal(tx, functional(1, tx[4]))
}

type refusal byte

func (e refusal) Error() string { return fmt.Sprintf("ECU declined the request (code %02X)", byte(e)) }

type fault struct{ Code, Status, Meaning string }

var descriptions = map[string]string{
	"P0105": "Manifold pressure circuit", "P0110": "Intake air temperature circuit",
	"P0115": "Coolant temperature circuit", "P0120": "Throttle position circuit",
	"P0130": "Upstream oxygen sensor circuit", "P0136": "Downstream oxygen sensor circuit",
	"P0230": "Fuel pump primary circuit", "P0300": "Random or multiple misfires",
	"P0301": "Cylinder 1 misfire", "P0302": "Cylinder 2 misfire", "P0303": "Cylinder 3 misfire", "P0304": "Cylinder 4 misfire",
	"P0335": "Crankshaft position circuit", "P0340": "Camshaft position circuit",
	"P0351": "Ignition coil A circuit", "P0352": "Ignition coil B circuit",
	"P0500": "Vehicle speed signal", "P0505": "Idle control system", "P0560": "System voltage",
	"P1300": "Phonic wheel learning (Fiat)", "U1600": "Start authorization (Fiat)",
}

func codeLabel(k string) string {
	if label := descriptions[k]; label != "" {
		return label
	}
	return "Check the Fiat fault definition"
}
func faultList(p []byte) ([]fault, error) {
	// This ECU may append its phonic-wheel flag outside the count. Only
	// accept the exact signature observed on the spare and in its firmware.
	if len(p) >= 5 && len(p) == 5+3*int(p[1]) && bytes.Equal(p[len(p)-3:], []byte{0x13, 0, 0xe0}) {
		f, err := faultList(p[:len(p)-3])
		if err != nil {
			return nil, err
		}
		return append(f, fault{"P1300", "0xE0", "Phonic wheel learning · appended outside count"}), nil
	}
	if len(p) < 2 || p[0] != 0x58 || len(p) != 2+3*int(p[1]) {
		return nil, errors.New("Unexpected fault record length or count. Keep the trace for review")
	}
	faults := make([]fault, 0, int(p[1]))
	for i := 2; i < len(p); i += 3 {
		if (p[i] == 0 && p[i+1] == 0) || (p[i] == 255 && p[i+1] == 255) {
			return nil, errors.New("Invalid fault record. Keep the trace for review")
		}
		code := fmt.Sprintf("%c%02X%02X", "PCBU"[p[i]>>6], p[i]&63, p[i+1])
		faults = append(faults, fault{code, fmt.Sprintf("0x%02X", p[i+2]), codeLabel(code)})
	}
	return faults, nil
}

type scanReport struct {
	ID                 *Result
	Time, Stage, Error string
	Faults             []fault
	Trace              []string
}

func readFaults(s line, r *scanReport, sleep func(time.Duration)) error {
	r.Stage = "Identify the ECU"
	if e := trial(s, r.ID, sleep); e != nil {
		r.ID.Error = e.Error()
		r.Stage = r.ID.Stage
		return e
	}
	if r.ID.Hardware != "IAW59FHW303" || r.ID.Family != "59FM3" {
		return errors.New("Expected IAW 59F.M3 HW303. Stopped after identification")
	}
	r.Stage = "Read Fiat fault memory"
	sleep(60 * time.Millisecond)
	log := &Result{}
	p, e := exchange(s, faultQuery(), log)
	r.Trace = log.Trace
	if e != nil {
		return e
	}
	r.Faults, e = faultList(p)
	if e == nil {
		r.Stage = "Fault scan complete"
	}
	return e
}
func scan(name string) *scanReport {
	id := newResult(name)
	r := &scanReport{ID: id, Time: id.Time, Stage: id.Stage}
	s, e := openPort(name)
	if e == nil {
		defer s.Close()
		e = readFaults(s, r, time.Sleep)
	}
	if e != nil {
		r.Error = e.Error()
	}
	return r
}

// Standard Mode 01 only. A 01 00 support bitmap is mandatory for each session.
type parameter struct {
	pid        byte
	name, unit string
	size       int
	convert    func([]byte) float64
}

func percent(b []byte) float64 { return float64(b[0]) * 100 / 255 }
func celsius(b []byte) float64 { return float64(b[0]) - 40 }
func trim(b []byte) float64    { return (float64(b[0]) - 128) * 100 / 128 }
func oxygen(b []byte) float64  { return float64(b[0]) / 200 }
func whole(b []byte) float64   { return float64(b[0]) }

var signals = []parameter{
	{0x0c, "Engine speed", "rpm", 2, func(b []byte) float64 { return float64(binary.BigEndian.Uint16(b)) / 4 }},
	{0x11, "Throttle", "%", 1, percent},
	{0x0b, "Intake pressure", "kPa", 1, whole},
	{0x04, "OBD load", "%", 1, percent},
	{0x05, "Coolant", "°C", 1, celsius},
	{0x0f, "Intake air", "°C", 1, celsius},
	{0x0e, "Spark advance", "°", 1, func(b []byte) float64 { return float64(b[0])/2 - 64 }},
	{0x0d, "Vehicle speed", "km/h", 1, whole},
	{0x03, "Fuel system 1", "status", 2, whole},
	{0x14, "Front O₂", "V", 2, oxygen},
	{0x15, "Rear O₂", "V", 2, oxygen},
	{0x06, "Short fuel trim", "%", 1, trim},
	{0x07, "Long fuel trim", "%", 1, trim},
}

func pidSize(pid byte) int {
	if pid == 0 || pid == 0x20 {
		return 4
	}
	for _, v := range obds() {
		if v.pid == pid {
			return v.size
		}
	}
	return 0
}

type event struct {
	Raw, Request             string
	ElapsedUS                int64
	Kind                     string
	Time                     string
	Round                    int
	PID, Name, Unit, Message string
	Value                    *float64
	Trace                    []string
}
type emitFunc func(event) error

func wait(ctx context.Context, d time.Duration) error {
	if d <= 0 {
		return ctx.Err()
	}
	t := time.NewTimer(d)
	defer t.Stop()
	select {
	case <-ctx.Done():
		return ctx.Err()
	case <-t.C:
		return ctx.Err()
	}
}

// A browser can cancel during the handshake or a slow read. Always let the
// BREAK release through, but never start another send after cancellation.
type cancellableLine struct {
	line
	ctx context.Context
}

func (s cancellableLine) Clear() error {
	if err := s.ctx.Err(); err != nil {
		return err
	}
	return s.line.Clear()
}
func (s cancellableLine) Break(on bool) error {
	if on && s.ctx.Err() != nil {
		return s.ctx.Err()
	}
	return s.line.Break(on)
}
func (s cancellableLine) Send(b []byte) error {
	if e := s.ctx.Err(); e != nil {
		return e
	}
	return s.line.Send(b)
}
func (s cancellableLine) Receive(b []byte) (int, error) {
	if e := s.ctx.Err(); e != nil {
		return 0, e
	}
	return s.line.Receive(b)
}

// Keep the port open for a bounded run. Emit each sample immediately so a
// cancelled scan retains completed samples and never invents missing readings.
func live(ctx context.Context, s line, rounds int, emit emitFunc, sleep func(time.Duration)) error {
	if rounds != 1 && rounds != 10 && rounds != 30 && rounds != 60 {
		return errors.New("Invalid sweep count")
	}
	return pollLive(ctx, s, rounds, signals, emit, sleep)
}

// The dual-port recorder supplies its own time limit when rounds is zero.
func pollLive(ctx context.Context, s line, rounds int, selected []parameter, emit emitFunc, sleep func(time.Duration)) error {
	return pollOBD(ctx, s, rounds, selected, emit, sleep, false)
}
func pollOBD(ctx context.Context, s line, rounds int, selected []parameter, emit emitFunc, sleep func(time.Duration), fast bool) error {
	origin := time.Now()
	if err := ctx.Err(); err != nil {
		return err
	}
	s = cancellableLine{s, ctx}
	log := &Result{}
	publish := func(v event) error {
		v.Time = stamp()
		v.ElapsedUS = time.Since(origin).Microseconds()
		v.Trace = log.Trace
		log.Trace = nil
		return emit(v)
	}
	err := initialize(s, log, functional(0x81), sleep)
	if e := publish(event{Kind: "start", Message: log.Stage}); e != nil {
		return e
	}
	if err != nil {
		return fmt.Errorf("%s: %w", log.Stage, err)
	}
	query := func(pid byte) ([]byte, error) {
		if e := wait(ctx, 60*time.Millisecond); e != nil {
			return nil, e
		}
		return exchange(s, functional(1, pid), log)
	}
	p, err := query(0)
	if err != nil {
		if e := publish(event{Kind: "mask", PID: "00"}); e != nil {
			return e
		}
		return fmt.Errorf("Supported PIDs: %w", err)
	}
	bits := binary.BigEndian.Uint32(p[2:])
	if e := publish(event{Kind: "mask", PID: "00", Message: fmt.Sprintf("%08X", bits)}); e != nil {
		return e
	}
	if bits == 0 {
		return errors.New("ECU advertised no Mode 01 parameters")
	}
	// Do not ask for a second support page unless the first mask and
	// operator selection both require it.
	pages := [2]uint32{bits, 0}
	for _, v := range selected {
		if v.pid <= 0x20 || bits&1 == 0 {
			continue
		}
		m, e := query(0x20)
		if e == nil {
			pages[1] = binary.BigEndian.Uint32(m[2:])
		}
		if err := publish(event{Kind: "mask", PID: "20", Message: fmt.Sprintf("%08X", pages[1])}); err != nil {
			return err
		}
		if e != nil {
			return fmt.Errorf("PID 20 support mask: %w", e)
		}
		break
	}
	for round := 1; rounds == 0 || round <= rounds; round++ {
		began := time.Now()
		seen := 0
		for _, v := range selected {
			pageIndex := (v.pid - 1) / 32
			flag := uint32(1) << (31 - (v.pid-1)%32)
			if pages[pageIndex]&flag == 0 {
				continue
			}
			ev := event{Kind: "sample", Round: round, PID: fmt.Sprintf("%02X", v.pid), Name: v.name, Unit: v.unit}
			p, e := query(v.pid)
			if e != nil {
				ev.Kind = "unavailable"
				ev.Message = e.Error()
				if err := publish(ev); err != nil {
					return err
				}
				// An individually unavailable sensor can be skipped. Never retry
				// unacknowledged, corrupt or otherwise unexpected exchanges.
				if e == refusal(0x22) || e == refusal(0x12) {
					pages[pageIndex] &^= flag
					continue
				}
				return fmt.Errorf("PID %02X: %w", v.pid, e)
			}
			ev.Raw = hexLine(p[2:])
			ev.Request = "01 " + ev.PID
			if v.pid == 1 {
				ev.Message = "MIL off"
				if p[2]&0x80 != 0 {
					ev.Message = "MIL on"
				}
			}
			value := v.convert(p[2:])
			ev.Value = &value
			if v.pid == 3 {
				ev.Message = map[byte]string{0: "Unavailable", 1: "Open loop · warm-up", 2: "Closed loop", 4: "Open loop · load or deceleration", 8: "Open loop · fault", 16: "Closed loop · fault"}[p[2]]
				if ev.Message == "" {
					ev.Message = fmt.Sprintf("Status 0x%02X", p[2])
				}
			}
			if e := publish(ev); e != nil {
				return e
			}
			seen++
		}
		if seen == 0 {
			return errors.New("No supported readings available for this sweep")
		}
		if !fast && (rounds == 0 || round < rounds) {
			if e := wait(ctx, time.Second-time.Since(began)); e != nil {
				return e
			}
		}
	}
	return nil
}
