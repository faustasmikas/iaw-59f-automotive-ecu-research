package main

import (
	"bytes"
	"context"
	"errors"
	"net/http/httptest"
	"runtime"
	"strings"
	"testing"
)

func normalSteps() []step {
	return append(idScript("IAW59FHW303"), step{[]byte{0x82, 0x10, 0xf1, 0x10, 0x81, 0x14}, []byte{0x50, 0x81}})
}
func sessionFake(plan string, steps []step, echo bool) ([]logStep, error) {
	s := &scripted{script: steps}
	s.echo = echo
	var out []logStep
	err := sessionRun(context.Background(), s, plan, func(v sessionEvent) error { out = append(out, *v.Step); return nil }, noWait)
	if len(s.script) != 0 {
		return nil, errors.New("skipped an expected request")
	}
	return out, err
}
func TestHeaderLog(t *testing.T) {
	for _, echo := range []bool{false, true} {
		for _, p := range [][]byte{{0x7f, 0x23, 0x11}, {0x7f, 0x23, 0x33}, append([]byte{0x63}, make([]byte, 32)...)} {
			script := append(normalSteps(), step{flashQuery(headerStart), p})
			out, err := sessionFake("header", script, echo)
			if len(out) != 4 || out[3].Session != "81 confirmed" || out[3].Echo != echo ||
				!out[3].ChecksumOK || out[3].Payload != hexLine(p) || out[3].ReplyBytes != len(p)+4 ||
				out[3].DataBytes != map[bool]int{true: 32}[p[0] == 0x63] || out[2].Session != "Not confirmed" {
				t.Fatal(out, err)
			}
			if (err == nil) != (p[0] == 0x63) || p[0] == 127 && err != refusal(p[2]) {
				t.Fatal(err)
			}
		}
	}
}
func TestSessionStops(t *testing.T) {
	for _, script := range [][]step{
		idScript("IAW59FHW304"), append(normalSteps()[:2], step{normalSteps()[2].tx, []byte{0x50, 0x82}}),
		append(normalSteps()[:2], step{normalSteps()[2].tx, []byte{127, 16, 0x12}}),
		append(normalSteps(), step{flashQuery(headerStart), []byte{0x63, 0}}),
	} {
		log, err := sessionFake("header", script, true)
		if err == nil || len(log) != len(script) || log[len(log)-1].Outcome == "Positive" {
			t.Fatal(err, log)
		}
	}
	ctx, cancel := context.WithCancel(context.Background())
	s := &scripted{script: normalSteps()}
	err := sessionRun(ctx, s, "header", func(v sessionEvent) error {
		if v.Step.Number == 2 {
			cancel()
		}
		return nil
	}, noWait)
	if !errors.Is(err, context.Canceled) || s.sent != 2 {
		t.Fatal(err, s.sent)
	}
}
func TestKeepAliveLog(t *testing.T) {
	ack := step{frame(16, 241, 0x3e), []byte{0x7e}}
	first := normalSteps()
	otherID := step{frame(16, 241, 26, 128), append([]byte{0x5a, 128}, first[1].payload[2:]...)}
	out, err := sessionFake("present", append(first, otherID, ack, ack), true)
	if err != nil || len(out) != 6 {
		t.Fatal(err, out)
	}
	fallback := step{frame(16, 241, 0x3e, 1), []byte{127, 0x3e, 0x12}}
	out, err = sessionFake("present01", append(normalSteps(), fallback, ack), false)
	if err != nil || len(out) != 5 || out[3].NRC != "12" {
		t.Fatal(out, err)
	}
	fallback.payload[2] = 0x33
	if _, err = sessionFake("present01", append(normalSteps(), fallback), false); err != refusal(0x33) {
		t.Fatal(err)
	}
	otherID.payload[59]++
	if _, err = sessionFake("records", append(normalSteps(), otherID), true); err == nil {
		t.Fatal("ID change")
	}
}
func TestMeasurementLog(t *testing.T) {
	first := normalSteps()
	script := append(first, step{frame(16, 241, 26, 128), append([]byte{0x5a, 128}, first[1].payload[2:]...)})
	if len(measurements) != 65 {
		t.Fatal("measurement set")
	}
	for i, m := range measurements {
		if i > 0 && measurements[i-1].id >= m.id {
			t.Fatal(m)
		}
		data := append([]byte{0x61, m.id}, make([]byte, m.width)...)
		if i == 1 {
			data = []byte{127, 0x21, 0x22}
		}
		script = append(script, step{[]byte{2, 33, m.id, 35 + m.id}, data})
	}
	out, err := sessionFake("records", script, true)
	if err != nil || len(out) != 69 || out[5].NRC != "22" || out[68].DataBytes != 11 {
		t.Fatal(err, len(out))
	}
}
func TestSessionFrames(t *testing.T) {
	req := localRequest(0x32, 2)
	short := []byte{4, 0x61, 0x32, 0, 0x50, 0xe7}
	ext := []byte{0x80, 0xf1, 0x10, 4, 0x61, 0x32, 0, 0x50}
	ext = append(ext, sum(ext))
	pend := frame(241, 16, 127, 33, 0x78)
	for _, wire := range [][]byte{short, ext} {
		raw := bytes.Join([][]byte{req.tx, pend, wire}, nil)
		for n := 1; n <= len(raw); n++ {
			var row logStep
			done, err := splitReply(raw[:n], req, &row)
			if err != nil || done != (n == len(raw)) || done && (row.Pending != 1 || row.Data != "00 50" || !row.Echo) {
				t.Fatal(n, err, row)
			}
		}
	}
	for _, raw := range [][]byte{append(short, 0), append(short[:5:5], 0), frame(241, 16, 127, 0x10, 0x11),
		frame(16, 241, 0x61, 0x32, 0, 1), frame(241, 16, 0x61, 0x33, 0, 1), bytes.Repeat(pend, 4)} {
		if _, err := splitReply(raw, req, &logStep{}); err == nil {
			t.Fatal(raw)
		}
	}
}
func TestSessionRoutes(t *testing.T) {
	d := &desk{addr: "localhost", key: "test"}
	for _, c := range []struct{ plan, bench, body, query string }{
		{"other", "yes", "", ""}, {"header", "", "", ""}, {"records", "yes", "input", ""}, {"present", "yes", "", "?extra=yes"},
	} {
		r := httptest.NewRequest("POST", "http://localhost/session-log"+c.query, strings.NewReader(c.body))
		if runtime.GOOS == "windows" {
			r.Header.Set("X-Port", "COM3")
		} else {
			r.Header.Set("X-Port", "/dev/ttyUSB42")
		}
		r.Header.Set("X-Lab-Key", d.key)
		r.Header.Set("X-Bench-Verified", c.bench)
		r.Header.Set("X-Session-Plan", c.plan)
		w := httptest.NewRecorder()
		d.ServeHTTP(w, r)
		if w.Code != 400 || !strings.Contains(w.Body.String(), "fixed session") {
			t.Fatal(w.Code, w.Body.String())
		}
	}
}
