package main

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

// Scripted responses never reach a serial port.
type step struct{ tx, payload []byte }
type scripted struct {
	demoLine
	script []step
}

func (s *scripted) Send(tx []byte) error {
	if len(s.script) == 0 || !bytes.Equal(s.script[0].tx, tx) {
		return fmt.Errorf("unexpected request %x", tx)
	}
	step := s.script[0]
	s.script = s.script[1:]
	s.sent++
	if s.echo {
		s.buf = append(s.buf, tx...)
	}
	s.buf = append(s.buf, frame(0xf1, 0x10, step.payload...)...)
	return nil
}
func noWait(time.Duration) {}
func idScript(hw string) []step {
	// Synthetic data and date. No user trace, timestamps or serial numbers.
	b := bytes.Repeat([]byte{' '}, 61)
	copy(b, "55181132")
	copy(b[11:], hw)
	b[22] = 0
	copy(b[23:], "18080MZ")
	b[34] = 0
	b[35] = 0
	copy(b[36:], "59FM3")
	copy(b[42:], []byte{0x0d, 7, 0x8f, 0x19, 0x91})
	copy(b[58:], []byte{0x24, 0x02, 0x29})
	return []step{{start(), []byte{0xc1, 0xef, 0x8f}}, {identify(), append([]byte{0x61, 0x80}, b...)}}
}
func TestExtendedIdentity(t *testing.T) {
	for _, echo := range []bool{true, false} {
		s := &scripted{script: idScript("IAW59FHW303")}
		s.echo = echo
		r := newResult("COM1")
		if e := trial(s, r, noWait); e != nil {
			t.Fatal(e)
		}
		r.ISO = "wrong"
		r.ProgrammingDate = "wrong"
		j, _ := json.Marshal(r)
		v, e := reviewID(bytes.NewReader(j))
		if e != nil || v.ISO != "0D 07 8F 19 91" || v.ProgrammingDate != "2024-02-29" || v.Part != "55181132" || v.Software != "18080MZ" || v.HardwareVersion != "00" || v.SoftwareVersion != "0000" {
			t.Fatal(e, v)
		}
	}
	for _, v := range [][]byte{{0xff, 0xff, 0xff}, {0x25, 0x02, 0x29}, {0, 0, 0}, {0x0a, 0x01, 0x12}, {0x22, 9}} {
		if programmingDate(v) != "" {
			t.Fatal("accepted invalid date", v)
		}
	}
}
func TestReadOnlyRequests(t *testing.T) {
	if fmt.Sprintf("%X", functional(0x81)) != "C133F18166" || fmt.Sprintf("%X", functional(1, 0)) != "C233F10100E7" || fmt.Sprintf("%X", faultQuery()) != "8410F11800FF009C" {
		t.Fatal("wire request changed")
	}
	for _, bad := range [][]byte{nil, {}, frame(0x10, 0xf1, 0x14), frame(0x10, 0xf1, 0x18), functional(4), functional(1, 2), functional(1, 0x20), frame(0x10, 0xf1, 1, 5), {0xc2, 0x33, 0xf1, 1, 5, 0}} {
		if allowed(bad) {
			t.Fatalf("allowed %x", bad)
		}
		s := &demoLine{}
		if _, e := exchange(s, bad, &Result{}); e == nil || s.sent != 0 {
			t.Fatal("transmitted disallowed request")
		}
	}
}
func TestFaultScan(t *testing.T) {
	for _, echo := range []bool{true, false} {
		s := &scripted{script: append(idScript("IAW59FHW303"), step{faultQuery(), []byte{0x58, 2, 0x01, 0x20, 0x80, 0xd6, 0, 0xe0}})}
		s.echo = echo
		r := &scanReport{ID: newResult("COM5")}
		if err := readFaults(s, r, noWait); err != nil {
			t.Fatal(err)
		}
		if len(r.Faults) != 2 || r.Faults[0].Code != "P0120" || r.Faults[1].Code != "U1600" || r.Faults[1].Status != "0xE0" || len(r.ID.Trace) != 4 || len(r.Trace) != 2 || s.sent != 3 {
			t.Fatal(r)
		}
	}
	s := &scripted{script: idScript("IAW59FHW304")}
	if err := readFaults(s, &scanReport{ID: newResult("COM4")}, noWait); err == nil || s.sent != 2 {
		t.Fatal("wrong controller accepted")
	}
	empty, e := faultList([]byte{0x58, 0})
	if e != nil || empty == nil || len(empty) != 0 {
		t.Fatal("empty list")
	}
	for _, bad := range [][]byte{{}, {0x58}, {0x58, 1}, {0x58, 0, 1, 2, 3}, {0x58, 1, 0, 0, 0}, {0x59, 0}} {
		if _, e := faultList(bad); e == nil {
			t.Fatalf("accepted %x", bad)
		}
	}
}
func liveScript(mask []byte) []step {
	return []step{{functional(0x81), []byte{0xc1, 0xef, 0x8f}}, {functional(1, 0), append([]byte{0x41, 0}, mask...)}}
}
func TestMode01Run(t *testing.T) {
	s := &scripted{script: liveScript([]byte{0xbe, 0x3e, 0xb8, 0x11})}
	s.echo = true
	responses := map[byte][]byte{12: {0x1f, 0x40}, 17: {255}, 11: {85}, 4: {0}, 5: {130}, 15: {60}, 14: {148}, 13: {55}, 3: {2, 0}, 20: {80, 255}, 21: {160, 0}, 6: {64}, 7: {192}}
	expected := map[byte]float64{12: 2000, 17: 100, 11: 85, 4: 0, 5: 90, 15: 20, 14: 10, 13: 55, 3: 2, 20: 0.4, 21: 0.8, 6: -50, 7: 50}
	for _, v := range signals {
		s.script = append(s.script, step{functional(1, v.pid), append([]byte{0x41, v.pid}, responses[v.pid]...)})
	}
	n := 0
	e := live(context.Background(), s, 1, func(v event) error {
		if len(v.Trace) != 2 || v.Time == "" {
			t.Fatal(v)
		}
		if v.Kind == "sample" {
			pid := signals[n].pid
			if v.Value == nil || *v.Value != expected[pid] || v.Round != 1 || v.PID != fmt.Sprintf("%02X", pid) {
				t.Fatal(v)
			}
			if pid == 3 && v.Message != "Closed loop" {
				t.Fatal(v)
			}
			n++
		}
		return nil
	}, noWait)
	if e != nil || n != 13 || len(s.script) != 0 {
		t.Fatal(e, n)
	}
}
func TestSupportedOnlyAndRefusal(t *testing.T) {
	s := &scripted{script: append(liveScript([]byte{8, 16, 0, 0}), step{functional(1, 12), []byte{0x41, 12, 0, 0}}, step{functional(1, 5), []byte{0x7f, 1, 0x22}})}
	var events []event
	e := live(context.Background(), s, 1, func(v event) error { events = append(events, v); return nil }, noWait)
	if e != nil || len(events) != 4 || *events[2].Value != 0 || events[3].Kind != "unavailable" || events[3].Value != nil {
		t.Fatal(e, events)
	}
	for _, payload := range [][]byte{{0x41, 5, 1}, {0x41, 12, 1}, {0x42, 12, 0, 1}, {0x7f, 1, 0x11}} {
		if _, err := parse(frame(0xf1, 0x10, payload...), functional(1, 12)); err == nil {
			t.Fatal("wrong PID, size or refusal accepted")
		}
	}
}
func TestStoppedCapture(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	s := &scripted{script: liveScript([]byte{0, 16, 0, 0})}
	emit := func(v event) error {
		if v.Kind == "mask" {
			cancel()
		}
		return nil
	}
	if live(ctx, s, 0, emit, noWait) == nil || s.sent != 0 {
		t.Fatal("invalid duration")
	}
	if err := live(ctx, s, 60, emit, noWait); !errors.Is(err, context.Canceled) || s.sent != 2 {
		t.Fatal("not stopped", err)
	}
	s = &scripted{script: liveScript([]byte{0, 0, 0, 0})}
	if e := live(context.Background(), s, 1, func(event) error { return nil }, noWait); e == nil || s.sent != 2 {
		t.Fatal("empty mask")
	}
}
func TestLiveHTTPBoundaries(t *testing.T) {
	d := &desk{addr: "127.0.0.1:1000", key: "test"}
	for _, path := range []string{"/live", "/faults"} {
		for _, k := range []string{"", "test"} {
			w := httptest.NewRecorder()
			q := httptest.NewRequest(http.MethodPost, "http://"+d.addr+path, strings.NewReader(""))
			q.Header.Set("X-Lab-Key", k)
			q.Header.Set("X-Port", "INVALID")
			d.ServeHTTP(w, q)
			if (k == "" && w.Code != 403) || (k != "" && w.Code != 400) {
				t.Fatal(path, w.Code)
			}
		}
	}
}
