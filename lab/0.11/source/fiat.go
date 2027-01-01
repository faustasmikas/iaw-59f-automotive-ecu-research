package main

import (
	"bytes"
	"context"
	"encoding/binary"
	"errors"
	"fmt"
	"net/http"
	"strings"
	"time"
)

// Local IDs belong to service 21, never to the Mode 01 support bitmap.
// Names are hypotheses where indicated. Preserve the bytes for offline review.
type channel struct{ ID, Name, Unit, Note string }
type group struct {
	ID, Name string
	Members  []byte
}

var records = []group{
	{"A0", "Fuel & spark", []byte{0x30, 0x31, 0x32, 0x33, 0x34, 0x35, 0x37, 0x39, 0x38}},
	{"A1", "Engine & lambda", []byte{0x30, 0x31, 0x32, 0x33, 0x34, 0x35, 0x39, 0x49, 0x4A, 0x3C}},
	{"A2", "Idle & sensors", []byte{0x30, 0x31, 0x32, 0x33, 0x34, 0x35, 0x3A, 0x3B, 0x3C}},
	{"A3", "Knock & corrections", []byte{0x30, 0x31, 0x35, 0x3D, 0x3E, 0x3F, 0x40, 0x41, 0x42, 0x43, 0x44}},
	{"A4", "Lambda", []byte{0x30, 0x31, 0x33, 0x49, 0x4A, 0x47, 0x48}},
	{"A5", "Monitor states", []byte{0x4D, 0x4E, 0x50, 0x51}},
	{"A6", "Status & speed", []byte{0x30, 0x53, 0x57, 0x58, 0x59, 0x5A, 0x5B, 0x5C}},
	{"A7", "Checks", []byte{0x76, 0x77, 0x78, 0x79}},
}
var fields = map[byte]string{
	0x30: "Engine speed", 0x31: "Intake pressure", 0x32: "Intake air", 0x33: "Coolant", 0x34: "Throttle angle",
	0x35: "Spark calculation", 0x37: "Spark output candidate", 0x38: "Air rate / load", 0x39: "Injection duration",
	0x3a: "Target idle", 0x3b: "Idle motor position", 0x3c: "Battery",
	0x45: "Front lambda signal", 0x46: "Rear lambda signal", 0x47: "Lambda integrator 1", 0x48: "Lambda integrator 2",
	0x49: "Lambda loop 1", 0x4A: "Lambda loop 2", 0x4B: "Lambda diagnostic 1", 0x4C: "Lambda diagnostic 2",
	0x52: "Purge command", 0x53: "Vehicle speed", 0x54: "Coil 1 charge", 0x55: "Coil 2 charge",
	0x56: "Power latch", 0x57: "Engine state", 0x60: "Atmospheric pressure", 0x67: "Calculated air pressure",
	0x6B: "Idle control field 1", 0x6C: "Idle control field 2", 0x6E: "Temperature lamp state",
	0x70: "Fan state", 0x71: "ECU distance", 0x72: "Programming count", 0x73: "Distance at programming",
}

func localChannel(id byte) channel {
	c := channel{fmt.Sprintf("%02X", id), fields[id], "raw", "Provisional label · native counts"}
	switch id {
	case 0x30, 0x3a:
		c.Unit, c.Note = "rpm", "Engine speed and target are separate"
	case 0x32, 0x33:
		c.Unit, c.Note = "°C", "ECU value · sensor faults can substitute a default"
	case 0x34:
		c.Unit, c.Note = "°", "Provisional ×0.1 · one bench point"
	case 0x3c:
		c.Unit, c.Note = "V", "Bench match · tenths of a volt"
	case 0x31, 0x60, 0x67:
		c.Unit, c.Note = "mbar", "Provisional pressure · check against a reference"
	case 0x35, 0x37:
		c.Note = "Provisional spark path · signed counts"
	case 0x38:
		c.Note = "Native rate · kg/h conversion unverified"
	case 0x39:
		c.Note = "Provisional injection field · time base unverified"
	case 0x45, 0x46:
		c.Unit, c.Note = "mV", "Narrowband · shared OBD conversion"
	case 0x47, 0x48:
		c.Unit, c.Note = "%", "OBD-equivalent correction · zero at 40000"
	case 0x53:
		c.Unit, c.Note = "km/h", "Shared with Mode 01 speed"
	case 0x56:
		c.Unit, c.Note = "ms", "Provisional · matches video magnitude"
	case 0x57:
		c.Note = "02 on the stationary spare"
	case 0x71:
		c.Unit, c.Note = "km", "Matched stationary scan · private"
	case 0x72:
		c.Unit, c.Note = "count", "Matched scan · ECU counter"
	case 0x73:
		c.Note = "Three bytes · scale unverified"
	}
	if id >= 0x3d && id <= 0x40 {
		c.Name = fmt.Sprintf("Spark correction %d", id-0x3c)
	}
	if id >= 0x41 && id <= 0x44 {
		c.Name = fmt.Sprintf("Knock signal %d", id-0x40)
	}
	if id >= 0x4d && id <= 0x51 || id >= 0x76 && id <= 0x79 {
		c.Name = "Monitor " + c.ID
		c.Note = "Raw diagnostic state"
	}
	if c.Name == "" {
		c.Name = "Local field " + c.ID
		c.Note = "Meaning unconfirmed"
	}
	return c
}
func width(id byte) int {
	for _, m := range measurements {
		if m.id == id {
			return m.width
		}
	}
	return 0
}
func localValue(id byte, b []byte) float64 {
	n := 0
	for _, v := range b {
		n = n*256 + int(v)
	}
	switch id {
	case 0x32, 0x33:
		return float64(n - 40)
	case 0x34, 0x3c:
		return float64(n) / 10
	case 0x35, 0x37:
		return float64(int16(n))
	case 0x47, 0x48:
		// Express the offset relative to the centre of the OBD conversion
		// interval, before the PID encoder rounds and saturates its output.
		return (float64(n) - 40000) / 100
	}
	return float64(n)
}
func obds() []parameter {
	return append(append([]parameter(nil), signals...),
		parameter{1, "MIL & stored DTC count", "codes", 4, func(b []byte) float64 { return float64(b[0] & 127) }},
		parameter{0x13, "O₂ locations", "mask", 1, whole}, parameter{0x1C, "OBD standard", "code", 1, whole},
		parameter{0x21, "Distance with MIL on", "km", 2, func(b []byte) float64 { return float64(word16(b)) }})
}
func channels() map[string][]channel {
	out := map[string][]channel{}
	for _, p := range obds() {
		out["obd"] = append(out["obd"], channel{fmt.Sprintf("%02X", p.pid), p.name, p.unit, "Mode 01"})
	}
	for _, m := range measurements {
		if m.id < 0xa0 {
			out["fiat"] = append(out["fiat"], localChannel(m.id))
		}
	}
	return out
}

type livePlan struct {
	rounds            int
	fast, fiat, group bool
	ids               []byte
	obd               []parameter
}

func chooseLive(q *http.Request) (livePlan, error) {
	var p livePlan
	bad := errors.New("Select a valid profile, pace, sweep count and unique channels")
	if q.ContentLength != 0 || len(q.TransferEncoding) > 0 || q.URL.RawQuery != "" {
		return p, bad
	}
	for _, h := range []string{"X-Sweeps", "X-Live-Mode", "X-Intervals", "X-Signals", "X-Grouped"} {
		if len(q.Header.Values(h)) > 1 {
			return p, bad
		}
	}
	h := q.Header.Get
	p.rounds = map[string]int{"1": 1, "10": 10, "30": 30, "60": 60, "300": 300, "1000": 1000}[h("X-Sweeps")]
	if p.rounds == 0 {
		return p, bad
	}
	mode := h("X-Live-Mode")
	if mode == "" && h("X-Signals") == "" && h("X-Grouped") == "" && h("X-Intervals") == "" {
		p.obd = signals
		return p, nil
	}
	p.fiat = mode == "fiat"
	p.fast = h("X-Intervals") == "fast"
	p.group = h("X-Grouped") == "yes"
	if !p.fast && h("X-Intervals") != "normal" || !p.group && h("X-Grouped") != "no" || p.group && !p.fiat || (!p.fiat && mode != "obd") {
		return p, bad
	}
	picks := strings.Split(h("X-Signals"), ",")
	if len(picks) > 64 || len(picks)*p.rounds > 16000 {
		return p, errors.New("Limit the run to 16,000 fields. Select fewer channels or sweeps")
	}
	selected := map[string]bool{}
	for _, id := range picks {
		selected[id] = true
	}
	if p.fiat {
		for _, m := range measurements {
			if m.id < 0xa0 && selected[fmt.Sprintf("%02X", m.id)] {
				p.ids = append(p.ids, m.id)
			}
		}
	} else {
		for _, v := range obds() {
			if selected[fmt.Sprintf("%02X", v.pid)] {
				p.obd = append(p.obd, v)
			}
		}
	}
	if len(p.ids)+len(p.obd) != len(picks) {
		return p, bad
	}
	return p, nil
}

type readBlock struct {
	id  byte
	ids []byte
}

func (b readBlock) size() int {
	n := 0
	for _, m := range b.ids {
		n += width(m)
	}
	return n
}

// Greedily cover the most remaining fields per transaction. Only emit selected
// values once, even when two groups have overlapping members.
func blocks(ids []byte, grouped bool) []readBlock {
	var out []readBlock
	left := map[byte]bool{}
	for _, id := range ids {
		left[id] = true
	}
	for grouped {
		best, count := -1, 1
		for i, g := range records {
			n := 0
			for _, id := range g.Members {
				if left[id] {
					n++
				}
			}
			if n > count || (n == count && best >= 0 && len(g.Members) < len(records[best].Members)) {
				best, count = i, n
			}
		}
		if best < 0 {
			break
		}
		g := records[best]
		out = append(out, readBlock{byte(0xa0 + best), g.Members})
		for _, id := range g.Members {
			delete(left, id)
		}
	}
	for _, id := range ids {
		if left[id] {
			out = append(out, readBlock{id, []byte{id}})
		}
	}
	return out
}
func normal(ctx context.Context, s line, r *Result, sleep func(time.Duration)) error {
	if err := trial(s, r, sleep); err != nil {
		return err
	}
	if len(r.idRecord) != 61 || !bytes.HasPrefix(r.idRecord, targetRecord) {
		return errors.New("ID mismatch. Requires " + targetLabel)
	}
	if err := ctx.Err(); err != nil {
		return err
	}
	sleep(60 * time.Millisecond)
	row := logStep{}
	req := sessionRequest{"Session 81", frame(0x10, 0xf1, 0x10, 0x81), []byte{0x50, 0x81}, 0, false}
	err := receiveStep(s, req, &row)
	r.Trace = append(r.Trace, "TX  "+hexLine(req.tx), "RX  "+row.RX)
	return err
}
func getRecord(s line, b readBlock, r *Result) ([]byte, error) {
	row := logStep{}
	req := localRequest(b.id, b.size())
	err := receiveStep(s, req, &row)
	r.Trace = append(r.Trace, "TX  "+hexLine(req.tx), "RX  "+row.RX)
	return row.rawData, err
}

func pollFiat(ctx context.Context, s line, p livePlan, emit emitFunc, sleep func(time.Duration)) error {
	s = cancellableLine{s, ctx}
	r := &Result{}
	err := normal(ctx, s, r, sleep)
	if e := emit(event{Kind: "start", Time: stamp(), Message: "Fiat identity and session 81", Trace: r.Trace}); e != nil {
		return e
	}
	r.Trace = nil
	if err != nil {
		return err
	}
	reads := blocks(p.ids, p.group)
	want := map[byte]bool{}
	for _, id := range p.ids {
		want[id] = true
	}
	unavailable := map[byte]bool{}
	began := time.Now()
	for round := 1; round <= p.rounds; round++ {
		start := time.Now()
		seen := map[byte]bool{}
		for _, b := range reads {
			if unavailable[b.id] {
				continue
			}
			sleep(60 * time.Millisecond)
			data, e := getRecord(s, b, r)
			at := time.Now()
			ev := event{Round: round, Time: at.UTC().Format(time.RFC3339Nano), ElapsedUS: at.Sub(began).Microseconds(), Request: fmt.Sprintf("21 %02X", b.id), Trace: r.Trace}
			r.Trace = nil
			if e != nil {
				ev.Kind = "unavailable"
				ev.PID = fmt.Sprintf("%02X", b.id)
				ev.Name = "Record " + ev.PID
				ev.Message = e.Error()
				if err := emit(ev); err != nil {
					return err
				}
				if (e == refusal(0x12) || e == refusal(0x22)) && b.id < 0xa0 {
					unavailable[b.id] = true
					continue
				}
				if b.id >= 0xa0 {
					return fmt.Errorf("Group %02X stopped. Switch off grouped reads for individual fields. %w", b.id, e)
				}
				return e
			}
			for _, id := range b.ids {
				part := data[:width(id)]
				data = data[width(id):]
				if seen[id] || !want[id] {
					continue
				}
				c := localChannel(id)
				v := localValue(id, part)
				ev.Kind = "sample"
				ev.PID = c.ID
				ev.Name = c.Name
				ev.Unit = c.Unit
				ev.Value = &v
				ev.Raw = hexLine(part)
				ev.Message = c.Note
				if err := emit(ev); err != nil {
					return err
				}
				seen[id] = true
				ev.Trace = nil
			}
		}
		if len(seen) == 0 {
			return errors.New("No available Fiat fields")
		}
		if round < p.rounds && !p.fast {
			if err := wait(ctx, time.Second-time.Since(start)); err != nil {
				return err
			}
		}
	}
	return nil
}
func stamp() string       { return time.Now().UTC().Format(time.RFC3339Nano) }
func word16(b []byte) int { return int(binary.BigEndian.Uint16(b)) }
