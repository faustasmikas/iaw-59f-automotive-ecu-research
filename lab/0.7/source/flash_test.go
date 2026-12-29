package main

import (
	"bytes"
	"context"
	"encoding/hex"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

// These deterministic patterns exist only in the tests. No ECU dump, serial
// number, device state or real hardware is needed.
func syntheticHeader() []byte {
	b := bytes.Repeat([]byte{0xbb}, 80)
	copy(b[13:], []byte{0x0d, 7, 0x8f, 0x19, 0x91, 0xaa, 0x55, 0xcc, 0x33})
	copy(b[22:], "18080MZ   ")
	copy(b[32:], []byte{0xaa, 0x55, 0xcc, 0x33})
	copy(b[36:], "55181132   ")
	copy(b[56:], "IAW59FHW303")
	copy(b[72:], "59FM3 ")
	return b
}
func syntheticData() []byte {
	b := make([]byte, 29216)
	for i := range b {
		b[i] = byte(i*7 + i/32 + i/8192)
	}
	return b
}
func headerSteps() []step {
	b := syntheticHeader()
	var a []step
	for i, addr := range []int{0x047F80, 0x047FA0, 0x047FC0} {
		a = append(a, step{flashQuery(addr), append([]byte{0x63}, b[i*32:min(80, (i+1)*32)]...)})
	}
	return a
}
func testPlan(data []byte) []step {
	a := append(idScript("IAW59FHW303"), headerSteps()...)
	if data != nil {
		for _, back := range []bool{false, true} {
			for i := 0; i < len(data); i += 32 {
				off := i
				if back {
					off = len(data) - 32 - i
				}
				a = append(a, step{flashQuery(0x48000 + off), append([]byte{0x63}, data[off:off+32]...)})
			}
		}
	}
	return append(a, headerSteps()...)
}
func priorCheck() *flashCheck {
	return &flashCheck{port: "COM3", when: time.Now(), id: idScript("IAW59FHW303")[1].payload[2:], header: syntheticHeader()}
}
func syntheticSession(l line) *flashSession {
	return &flashSession{ctx: context.Background(), wire: l, pause: noWait, emit: func(flashEvent) error { return nil }}
}

func TestFlashFrames(t *testing.T) {
	for n, want := range map[int]string{
		0x47f80: "8510F123047F8020CC", 0x47fa0: "8510F123047FA020EC", 0x47fc0: "8510F123047FC010FC",
		0x48000: "8510F123048000204D", 0x4f200: "8510F12304F20020BF",
	} {
		b := flashQuery(n)
		if fmt.Sprintf("%X", b) != want || !allowed(b) {
			t.Fatalf("frame for %X: %X", n, b)
		}
		for j := range b {
			forged := bytes.Clone(b)
			forged[j] ^= 1
			if allowed(forged) {
				t.Fatalf("accepted modified packet %x", forged)
			}
		}
	}
	for i := -1; i <= 0x50000; i++ {
		expected := i == 0x47f80 || i == 0x47fa0 || i == 0x47fc0 || (i >= 0x48000 && i < 0x4f220 && i%32 == 0)
		if (flashQuery(i) != nil) != expected {
			t.Fatalf("unexpected address %06x", i)
		}
	}
	l := &scripted{}
	for _, b := range [][]byte{
		frame(0x10, 0xf1, 0x23, 4, 0x7f, 0x80, 16),
		frame(0x10, 0xf1, 0x23, 4, 0x7f, 0xd0, 16),
		frame(0x10, 0xf1, 0x23, 4, 0x7f, 0xc0, 32),
		frame(0x10, 0xf1, 0x23, 4, 0x80, 1, 32),
		frame(0x10, 0xf1, 0x23, 4, 0xf2, 0x20, 32),
		frame(0x10, 0xf1, 0x23, 0, 0, 0, 32),
		frame(0x10, 0xf1, 0x23, 4, 0x80, 0, 255),
		frame(0x10, 0xf1, 0x3d, 4, 0x80, 0, 32),
		frame(0x10, 0xf1, 0x27, 1), functional(0x23, 4, 0x80, 0, 32),
	} {
		if _, err := exchange(l, b, &Result{}); err == nil || l.sent != 0 {
			t.Fatalf("unsupported request %X", b)
		}
	}
}

func TestFlashParsing(t *testing.T) {
	tx := flashQuery(0x47f80)
	p := headerSteps()[0].payload
	rx := frame(0xf1, 0x10, p...)
	ext := append([]byte{0x80, 0xf1, 0x10, byte(len(p))}, p...)
	ext = append(ext, sum(ext))
	for _, b := range [][]byte{rx, append(bytes.Clone(tx), rx...), ext, append(bytes.Clone(tx), ext...)} {
		for n := 0; n < len(b); n++ {
			if result, err := parse(b[:n], tx); result != nil || err != nil {
				t.Fatalf("truncated at %d: %x %v", n, result, err)
			}
		}
		if result, err := parse(b, tx); err != nil || !bytes.Equal(result, p) {
			t.Fatal(result, err)
		}
	}
	corrupt := bytes.Clone(rx)
	corrupt[len(corrupt)-1] ^= 1
	for _, invalid := range [][]byte{
		corrupt, append(rx, 0), frame(0xf1, 0x10, p[:32]...), frame(0xf1, 0x10, append(p, 0)...),
		frame(0x10, 0xf1, p...), frame(0xf1, 0x10, append([]byte{0x61}, p[1:]...)...),
		frame(0xf1, 0x10, 0x7f, 0x21, 0x11), frame(0xf1, 0x10, 0x7f, 0x23, 0x11, 1),
	} {
		if _, err := parse(invalid, tx); err == nil {
			t.Fatalf("accepted malformed reply %x", invalid)
		}
	}
}

func TestFlashTargetAndExpiry(t *testing.T) {
	for i := 0; i < 47; i++ {
		a := testPlan(nil)
		a[1].payload[i+2] ^= 1
		l := &scripted{script: a}
		if check, out, err := syntheticSession(l).run("COM3", "header", nil); err == nil || out != nil || check != nil || l.sent != 2 {
			t.Fatalf("target byte %d", i)
		}
	}
	// The earlier reference M3 has the wrong software and Fiat number.
	old := &demoLine{}
	if _, out, err := syntheticSession(old).run("COM3", "header", nil); err == nil || out != nil || old.sent != 2 {
		t.Fatal("1812 allowed")
	}
	now := time.Now()
	c := priorCheck()
	c.when = now
	if !c.valid("COM3", now) || c.valid("COM3", now.Add(10*time.Minute)) || c.valid("COM4", now) || c.valid("COM3", now.Add(-time.Millisecond)) {
		t.Fatal("port/time requirement")
	}
	for _, scope := range []string{"", "custom", "full", "calibration"} {
		l := &scripted{script: testPlan(nil)}
		if _, out, err := syntheticSession(l).run("COM3", scope, nil); err == nil || out != nil || l.sent != 0 {
			t.Fatal(scope)
		}
	}
	for i, want := range []int{2, 3} {
		c := priorCheck()
		if i == 0 {
			c.id[59]++
		} else {
			c.header[0]++
		}
		l := &scripted{script: testPlan(nil)}
		if _, out, err := syntheticSession(l).run("COM3", "calibration", c); err == nil || out != nil || l.sent != want {
			t.Fatal(i, l.sent, err)
		}
	}
	for _, where := range []int{13, 18, 22, 32, 36, 56, 64, 72} {
		a := testPlan(nil)
		a[2+where/32].payload[1+where%32] ^= 1
		l := &scripted{script: a}
		if c, out, err := syntheticSession(l).run("COM3", "header", nil); err == nil || out != nil || c != nil || l.sent != 3+where/32 {
			t.Fatalf("wrong header byte %d, transmitted %d", where, l.sent)
		}
	}
}

func TestFlashRefusalAndCancellation(t *testing.T) {
	for _, nrc := range []byte{0x11, 0x12, 0x21, 0x22, 0x31, 0x33, 0x80, 0xfe} {
		a := testPlan(nil)
		a[2].payload = []byte{0x7f, 0x23, nrc}
		l := &scripted{script: a}
		s := syntheticSession(l)
		var last flashEvent
		s.emit = func(e flashEvent) error { last = e; return nil }
		c, out, err := s.run("COM3", "header", nil)
		if err != refusal(nrc) || out != nil || c != nil || l.sent != 3 || s.progress.Received != 0 {
			t.Fatal(nrc, l.sent, err)
		}
		report := failure(s.progress, err)
		if report.Code != fmt.Sprintf("%02X", nrc) || report.Kind != "error" || report.Address != "0x047F80" || len(last.Trace) != 2 || last.Output != nil {
			t.Fatal(report, last)
		}
	}
	for _, cancelAfter := range []int{1, 2, 5, 6, 913 + 5, 1832 + 1} {
		l := &scripted{script: testPlan(syntheticData())}
		ctx, cancel := context.WithCancel(context.Background())
		s := syntheticSession(l)
		s.ctx = ctx
		count := 0
		s.emit = func(e flashEvent) error {
			count++
			if count == cancelAfter {
				cancel()
			}
			return nil
		}
		c, out, err := s.run("COM3", "calibration", priorCheck())
		cancel()
		if err != context.Canceled || out != nil || c != nil || l.sent != cancelAfter+1 {
			t.Fatal(cancelAfter, l.sent, err)
		}
	}
	l := &scripted{script: testPlan(nil)}
	s := syntheticSession(l)
	s.emit = func(e flashEvent) error { return errors.New("browser disconnected") }
	if c, out, err := s.run("COM3", "header", nil); err == nil || c != nil || out != nil || l.sent != 2 {
		t.Fatal(err)
	}
}

func TestFlashMismatchAndBlank(t *testing.T) {
	for _, i := range []int{5 + 913, 5 + 913 + 735, 5 + 1826, 5 + 1826 + 2} {
		a := testPlan(syntheticData())
		a[i].payload[1] ^= 1
		l := &scripted{script: a}
		if c, out, err := syntheticSession(l).run("COM3", "calibration", priorCheck()); err == nil || out != nil || c != nil || l.sent != i+1 {
			t.Fatal(i, l.sent, err)
		}
	}
	for _, data := range [][]byte{make([]byte, 29216), bytes.Repeat([]byte{0xff}, 29216), bytes.Repeat([]byte{0x17, 0x33}, 14608), bytes.Repeat([]byte{255, 0, 0, 255, 255, 255, 0, 255}, 3652)} {
		l := &scripted{script: testPlan(data)}
		if _, out, err := syntheticSession(l).run("COM3", "calibration", priorCheck()); err == nil || out != nil || l.sent != 5+913 {
			t.Fatal(l.sent, err)
		}
	}
	a := testPlan(nil)
	a[5].payload[1]++
	l := &scripted{script: a}
	if c, out, err := syntheticSession(l).run("COM3", "header", nil); err == nil || out != nil || c != nil || l.sent != 6 {
		t.Fatal(l.sent, err)
	}
}

// Decode the export independently, without using the HEX encoder, so gaps,
// wrong endianness and record checksum errors fail the test.
func verifyFlashHEX(t *testing.T, text string, data []byte) {
	t.Helper()
	m := map[int]byte{}
	lines := strings.Split(strings.TrimSuffix(text, "\r\n"), "\r\n")
	if lines[0] != ":020000040004F6" || lines[len(lines)-1] != ":00000001FF" {
		t.Fatal("HEX boundaries")
	}
	for _, line := range lines[1 : len(lines)-1] {
		b, err := hex.DecodeString(strings.TrimPrefix(line, ":"))
		if err != nil || len(b) != 21 || b[0] != 16 || b[3] != 0 || sum(b) != 0 {
			t.Fatal("bad record", line)
		}
		for i, v := range b[4:20] {
			a := 0x40000 + int(b[1])*256 + int(b[2]) + i
			if _, ok := m[a]; ok {
				t.Fatalf("duplicate address %X", a)
			}
			m[a] = v
		}
	}
	if len(m) != 80+len(data) {
		t.Fatal(len(m))
	}
	for offset, part := range map[int][]byte{0x47f80: syntheticHeader(), 0x48000: data} {
		for i, v := range part {
			if got, ok := m[offset+i]; !ok || got != v {
				t.Fatalf("wrong byte %X", offset+i)
			}
		}
	}
}

func TestFlashSuccess(t *testing.T) {
	for _, echo := range []bool{true, false} {
		l := &scripted{script: testPlan(nil)}
		l.echo = echo
		s := syntheticSession(l)
		c, out, err := s.run("COM3", "header", nil)
		if err != nil || !c.valid("COM3", time.Now()) || l.sent != 8 || s.progress.Received != 160 || out.Calibration != nil || out.CalibrationSHA256 != "" || out.HeaderSHA256 != digest(syntheticHeader()) {
			t.Fatal(err, l.sent, s.progress)
		}
		verifyFlashHEX(t, out.HEX, nil)
		data := syntheticData()
		l = &scripted{script: testPlan(data)}
		l.echo = echo
		s = syntheticSession(l)
		nEvents := 0
		s.emit = func(e flashEvent) error {
			if e.Kind == "block" {
				nEvents++
				if e.Received > e.Total || len(e.Trace) != 2 || e.Output != nil {
					t.Fatal(e)
				}
			}
			return nil
		}
		next, out, err := s.run("COM3", "calibration", c)
		if err != nil || next != nil || nEvents != 1832 || l.sent != 1834 || s.progress.Received != 58592 || !bytes.Equal(out.Calibration, data) || out.CalibrationSHA256 != digest(data) {
			t.Fatal(err, nEvents, l.sent, s.progress)
		}
		verifyFlashHEX(t, out.HEX, data)
	}
}

// A full valid response followed later by a second, unrequested response.
type trailingLine struct {
	*scripted
	added bool
}

func (l *trailingLine) Receive(b []byte) (int, error) {
	if l.sent == 3 && len(l.buf) == 0 && !l.added {
		l.added = true
		return copy(b, []byte{0xa1, 0xf1, 0x10}), nil
	}
	return l.scripted.Receive(b)
}
func TestFlashTrailingBytes(t *testing.T) {
	l := &trailingLine{scripted: &scripted{script: testPlan(nil)}}
	s := syntheticSession(l)
	var last flashEvent
	s.emit = func(e flashEvent) error { last = e; return nil }
	if c, out, err := s.run("COM3", "header", nil); err == nil || c != nil || out != nil || l.sent != 3 || len(last.Trace) != 3 {
		t.Fatal(l.sent, last, err)
	}
}
func TestFlashHTTPGuards(t *testing.T) {
	d := &desk{addr: "127.0.0.1:23456", key: "test"}
	q := httptest.NewRequest(http.MethodPost, "http://"+d.addr+"/flash", nil)
	w := httptest.NewRecorder()
	d.ServeHTTP(w, q)
	if w.Code != 403 {
		t.Fatal(w.Code)
	}
	q.Header.Set("X-Lab-Key", d.key)
	d.lock.Lock()
	w = httptest.NewRecorder()
	d.ServeHTTP(w, q)
	d.lock.Unlock()
	if w.Code != 409 {
		t.Fatal(w.Code)
	}
	for _, v := range []struct {
		scope, confirm, body, suffix string
		status                       int
	}{
		{"header", "", "", "", 400}, {"unknown", "yes", "", "", 400}, {"header", "yes", "x", "", 400}, {"header", "yes", "", "?address=0", 400}, {"calibration", "yes", "", "", 409},
	} {
		q := httptest.NewRequest("POST", "/flash"+v.suffix, strings.NewReader(v.body))
		q.Header.Set("X-Flash-Scope", v.scope)
		q.Header.Set("X-Bench-Verified", v.confirm)
		w := httptest.NewRecorder()
		if streamFlash(w, q, "COM3", nil) != nil || w.Code != v.status {
			t.Fatal(v, w.Code)
		}
	}
}

// Deliver the raw bytes in one read or byte by byte. In both cases the peer
// must see just one request irrespective of any response-pending frames.
type flashRawLine struct {
	demoLine
	limit int
}

func (l *flashRawLine) Send(b []byte) error { l.sent++; return nil }
func (l *flashRawLine) Receive(b []byte) (int, error) {
	n := copy(b[:min(l.limit, len(b))], l.buf)
	l.buf = l.buf[n:]
	return n, nil
}

func TestFlashPending(t *testing.T) {
	tx := flashQuery(headerStart)
	p := headerSteps()[0].payload
	ack := frame(0xf1, 0x10, p...)
	denied := frame(0xf1, 0x10, 0x7f, 0x23, 0x33)
	hdr := bytes.Clone(pendingShort)
	hdr[6] ^= 0x40
	for _, limit := range []int{1, 4, 50, 280} {
		for _, v := range []struct {
			parts   [][]byte
			ok      bool
			message string
		}{
			{[][]byte{tx, pendingShort, ack}, true, ""},
			{[][]byte{pendingLong, pendingShort, pendingLong, ack}, true, ""},
			{[][]byte{pendingShort, denied}, false, "code 33"},
			{[][]byte{tx, pendingLong, tx, ack}, false, "second echo"},
			{[][]byte{tx, pendingShort, hdr, ack}, false, ""},
			{[][]byte{bytes.Repeat(pendingShort, 4), ack}, false, "Too many pending"},
		} {
			l := &flashRawLine{limit: limit}
			l.buf = bytes.Join(v.parts, nil)
			res := &Result{}
			reply, err := exchange(l, tx, res)
			if l.sent != 1 || len(res.Trace) != 2 || (err == nil) != v.ok || v.ok && !bytes.Equal(p, reply) || err != nil && !strings.Contains(err.Error(), v.message) {
				t.Fatal(limit, l.sent, reply, err, v)
			}
		}
	}
}

func TestFlashNoReply(t *testing.T) {
	for _, tc := range []struct {
		msg string
		rx  []byte
	}{
		{"echo only", flashQuery(headerStart)}, {"No ECU response", nil}, {"Incomplete response", []byte{0xa1, 0xf1, 0x10, 0x63}},
		{"No complete final reply", pendingShort},
	} {
		t.Run(tc.msg, func(t *testing.T) {
			t.Parallel()
			l := &flashRawLine{limit: 40}
			l.buf = tc.rx
			if _, err := exchange(l, flashQuery(headerStart), &Result{}); err == nil || !strings.Contains(err.Error(), tc.msg) || l.sent != 1 {
				t.Fatal(l.sent, err)
			}
		})
	}
}

type breakLine struct {
	demoLine
	breaks []bool
}

func (l *breakLine) Break(on bool) error { l.breaks = append(l.breaks, on); return nil }

func TestFlashInitCancelled(t *testing.T) {
	for _, step := range []int{1, 2} {
		ctx, cancel := context.WithCancel(context.Background())
		l := &breakLine{}
		s := syntheticSession(l)
		s.ctx = ctx
		calls := 0
		s.pause = func(d time.Duration) {
			calls++
			if calls == step {
				cancel()
			}
		}
		_, out, err := s.run("COM3", "header", nil)
		cancel()
		if err != context.Canceled || l.sent != 0 || out != nil || len(l.breaks) != 2*(step-1) || step == 2 && l.breaks[1] {
			t.Fatal(step, l.breaks, l.sent, err)
		}
	}
}
