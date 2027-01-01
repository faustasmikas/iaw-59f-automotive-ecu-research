package main

import (
	"bytes"
	"context"
	"fmt"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

func guardSteps() []step {
	steps := append(normalSteps(), step{faultQuery(), []byte{0x58, 1, 1, 0x20, 0xe1}})
	for _, d := range [][]byte{{0x3c, 0, 133}, {0x57, 2}, {0x53, 0, 0}, {0x30, 0, 0}} {
		steps = append(steps, step{localRequest(d[0], len(d)-1).tx, append([]byte{0x61}, d...)})
	}
	return steps
}
func mockOperation(t *testing.T, key string) (operation, *approval) {
	t.Helper()
	op, ok := lookupAction(key)
	if !ok {
		t.Fatal(key)
	}
	r := serviceResult{Port: "fixture"}
	s := &scripted{script: guardSteps()}
	if err := r.perform(context.Background(), s, op, nil, noWait, wait); err != nil || r.Attempted || len(s.script) != 0 {
		t.Fatal(err)
	}
	return op, &approval{"test", "fixture", op, time.Now().Add(time.Minute), r.ID.idRecord, r.Before}
}
func TestServiceInterlocks(t *testing.T) {
	for _, test := range []string{"identity", "newid", "changed", "voltage", "state", "speed", "rpm", "expired", "otherport", "otherop", "cancelled", "mask", "offline"} {
		op, a := mockOperation(t, "clear")
		steps := guardSteps()
		ctx, cancel := context.WithCancel(context.Background())
		switch test {
		case "identity":
			steps[1].payload[2] = 'X'
		case "newid":
			steps[1].payload[62] = 1
		case "changed":
			steps[3].payload[4] = 0xe2
		case "voltage":
			steps[4].payload[3] = 146
		case "state":
			steps[5].payload[2] = 4
		case "speed":
			steps[6].payload[3] = 1
		case "rpm":
			steps[7].payload[3] = 1
		case "expired":
			a.expires = time.Time{}
		case "otherport":
			a.port = "different"
		case "otherop":
			a.op, _ = lookupAction("mil")
		case "cancelled":
			cancel()
		case "mask":
			steps[7].payload = []byte{0x7f, 0x21, 0x22}
		case "offline":
			steps[3].payload = []byte{0x58, 0, 0, 1, 2}
		}
		r := serviceResult{Port: "fixture"}
		s := &scripted{script: steps}
		err := r.perform(ctx, s, op, a, noWait, wait)
		cancel()
		if err == nil || r.Attempted || s.sent > 8 {
			t.Fatalf("%s escaped gate: %+v", test, r)
		}
	}
}
func TestClearAndExtraLearningFlag(t *testing.T) {
	op, a := mockOperation(t, "clear")
	for _, post := range [][]byte{{0x58, 0}, {0x58, 1, 1, 0x20, 0xe1}, {0x58, 1, 1, 0x20, 0xe1, 0x13, 0, 0xe0}, {0x58, 0, 0x13, 0, 0xe1}} {
		s := &scripted{script: append(guardSteps(), step{frame(16, 241, 0x14, 0xff, 0), []byte{0x54, 0xff, 0}}, step{faultQuery(), post})}
		s.echo = true
		r := serviceResult{Port: "fixture"}
		err := r.perform(context.Background(), s, op, a, noWait, wait)
		if !r.Acknowledged || s.sent != 10 {
			t.Fatal(r)
		}
		if len(post) == 5 && post[1] == 0 {
			if err == nil || r.VerifiedScan {
				t.Fatal("accepted foreign tail")
			}
		} else if err != nil || !r.VerifiedScan || len(r.After) != (len(post)-2)/3 {
			t.Fatal(err, r)
		}
	}
}
func TestOutputDispatchAndRelease(t *testing.T) {
	names := map[string]byte{"ac": 1, "coil1": 2, "coil2": 3, "idle": 4, "pump": 5, "tach": 6, "inj1": 8, "inj2": 9, "inj3": 10, "inj4": 11, "fan1": 12, "fan2": 13, "front": 14, "rear": 15, "purge": 16, "mil": 17, "temp": 20}
	if len(operations) != 20 {
		t.Fatal(len(operations))
	}
	for name, id := range names {
		op, a := mockOperation(t, name)
		if op.id != id {
			t.Fatal(op)
		}
		s := &scripted{script: append(guardSteps(), step{frame(16, 241, 0x30, id, 7), []byte{0x70, id, 7}}, step{frame(16, 241, 0x30, id, 0), []byte{0x70, id, 0}})}
		ctx, cancel := context.WithCancel(context.Background())
		r := serviceResult{Port: "fixture"}
		held := false
		err := r.perform(ctx, s, op, a, noWait, func(c context.Context, d time.Duration) error {
			held = d == 2200*time.Millisecond
			cancel()
			return c.Err()
		})
		cancel()
		if err != nil || !held || !r.ReleaseAcknowledged || !r.Acknowledged || s.sent != 10 {
			t.Fatal(name, r, err)
		}
	}
}
func TestReleaseOnAmbiguousStart(t *testing.T) {
	for _, k := range []string{"refused", "bad-ack", "bad-release", "lost-ack"} {
		op, a := mockOperation(t, "mil")
		start := []byte{0x70, 17, 7}
		end := []byte{0x70, 17, 0}
		switch k {
		case "refused":
			start = []byte{0x7f, 0x30, 0x22}
		case "bad-ack":
			start[1] = 0x14
		case "bad-release":
			end = []byte{0x7f, 0x30, 0x12}
		case "lost-ack":
			start = nil
		}
		s := &scripted{script: append(guardSteps(), step{frame(16, 241, 0x30, 17, 7), start}, step{frame(16, 241, 0x30, 17, 0), end})}
		r := serviceResult{Port: "fixture"}
		err := r.perform(context.Background(), s, op, a, noWait, func(context.Context, time.Duration) error { return nil })
		if err == nil || r.ReleaseAttempted != (k != "refused") || r.ReleaseAcknowledged != (k == "bad-ack" || k == "lost-ack") {
			t.Fatal(k, r, err)
		}
		if k == "bad-release" && !strings.Contains(err.Error(), "Cut bench power") {
			t.Fatal(err)
		}
	}
}
func TestResetIsolation(t *testing.T) {
	for key, id := range map[string]byte{"adaptive": 0x7e, "phonic": 0x7d} {
		op, a := mockOperation(t, key)
		r := serviceResult{Port: "fixture"}
		tx := frame(16, 241, 0x30, id, 4)
		if allowed(tx) {
			t.Fatal("allowed in read-only path")
		}
		s := &scripted{script: append(guardSteps(), step{tx, []byte{0x70, id, 4}}, step{faultQuery(), []byte{0x58, 0}})}
		if err := r.perform(context.Background(), s, op, a, noWait, wait); err != nil || r.ReleaseAttempted || !r.VerifiedScan || s.sent != 10 {
			t.Fatal(err, r)
		}
	}
}
func TestNoUserCommandOrTicketReplay(t *testing.T) {
	op, a := mockOperation(t, "clear")
	a.port = "/dev/ttyUSB42"
	d := desk{addr: "localhost", key: "lab", ticket: a}
	for i, path := range []string{"/run-service", "/run-service", "/prepare-service", "/run-service"} {
		q := httptest.NewRequest("POST", "http://localhost"+path, nil)
		q.Header.Set("X-Lab-Key", "lab")
		q.Header.Set("X-Port", a.port)
		q.Header.Set("X-Bench-Verified", "yes")
		q.Header.Set("X-Action", op.Key)
		q.Header.Set("X-Approval", a.token)
		q.Header.Set("X-Isolated", "loads-disconnected")
		if i > 0 {
			q.Header.Set("X-Confirm", "CLEAR DTC")
		}
		if i == 2 {
			q.Header.Set("X-Action", "307E04")
		}
		if i == 3 {
			q.Header.Add("X-Action", "adaptive")
		}
		w := httptest.NewRecorder()
		d.ServeHTTP(w, q)
		if w.Code < 400 || d.ticket != nil {
			t.Fatal(w.Code)
		}
	}
}
func TestGroupedLive(t *testing.T) {
	if len(channels()["fiat"]) != 64 || len(channels()["obd"]) != 17 {
		t.Fatal("channel inventory")
	}
	for i, g := range records {
		id := byte(i + 0xa0)
		list := blocks(g.Members, true)
		if len(list) != 1 || list[0].id != id {
			t.Fatal(g.ID, list)
		}
		n := []int{18, 18, 18, 22, 12, 4, 11, 4}[i]
		if n != list[0].size() {
			t.Fatal(g.ID, n, list[0].size())
		}
		reply := append([]byte{0x61, id}, make([]byte, n)...)
		s := &scripted{script: append(normalSteps(), step{localRequest(id, n).tx, reply})}
		var evs []event
		err := pollFiat(context.Background(), s, livePlan{fiat: true, rounds: 1, group: true, ids: g.Members}, func(e event) error { evs = append(evs, e); return nil }, noWait)
		if err != nil || s.sent != 4 || len(evs) != 1+len(g.Members) {
			t.Fatal(err, evs)
		}
		for j, ev := range evs[1:] {
			if ev.Time != evs[1].Time || ev.PID != fmt.Sprintf("%02X", g.Members[j]) || ev.Value == nil {
				t.Fatal(g, ev)
			}
		}
	}
}
func TestStrictLive(t *testing.T) {
	for _, ids := range []string{"", "3C,3C", "A0", "80", "30 31", "30,00", "7A", "3c"} {
		q := httptest.NewRequest("POST", "/live", nil)
		q.Header.Set("X-Sweeps", "1")
		q.Header.Set("X-Intervals", "fast")
		q.Header.Set("X-Live-Mode", "fiat")
		q.Header.Set("X-Grouped", "yes")
		q.Header.Set("X-Signals", ids)
		if _, err := chooseLive(q); err == nil {
			t.Fatal(ids)
		}
	}
	for _, p := range [][]byte{{0x61, 0xa6, 1}, {0x7f, 0x21, 0x12}, {0x61, 0xa7, 1}} {
		s := &scripted{script: append(normalSteps(), step{localRequest(0xa6, 11).tx, p})}
		err := pollFiat(context.Background(), s, livePlan{fiat: true, rounds: 10, group: true, ids: []byte{0x57, 0x53}}, func(e event) error {
			if e.Kind == "sample" {
				t.Fatal(e)
			}
			return nil
		}, noWait)
		if err == nil || s.sent != 4 {
			t.Fatal(err)
		}
	}
	if localValue(0x71, []byte{1, 2, 3}) != 66051 || localValue(0x32, []byte{0, 80}) != 40 || localValue(0x35, []byte{255, 255}) != -1 {
		t.Fatal("unit conversion")
	}
	if !bytes.Contains([]byte(page), []byte(`Idle \u0026 sensors`)) {
		t.Fatal("catalogue")
	}
}

func TestMILDistanceMask(t *testing.T) {
	for _, valid := range []bool{false, true} {
		steps := liveScript([]byte{0xbe, 0x3e, 0xb8, 0x11})
		var mask byte
		if valid {
			mask = 0x80
		}
		steps = append(steps, step{functional(1, 0x20), []byte{0x41, 0x20, mask, 0, 0, 0}})
		if valid {
			steps = append(steps, step{functional(1, 0x21), []byte{0x41, 0x21, 0x1, 0x40}})
		}
		s := &scripted{script: steps}
		var value float64
		params := obds()
		e := pollOBD(context.Background(), s, 1, params[len(params)-1:], func(ev event) error {
			if ev.Value != nil {
				value = *ev.Value
			}
			return nil
		}, noWait, true)
		if (e == nil) != valid || len(s.script) != 0 || valid && value != 320 {
			t.Fatal(e, s.script, value)
		}
	}
}
func TestLocalIntegrators(t *testing.T) {
	for _, id := range []byte{0x47, 0x48} {
		if localValue(id, []byte{0x9c, 0x40}) != 0 || localValue(id, []byte{0xa0, 0x28}) != 10 || localValue(id, []byte{0x98, 0x58}) != -10 {
			t.Fatal(id)
		}
	}
}
