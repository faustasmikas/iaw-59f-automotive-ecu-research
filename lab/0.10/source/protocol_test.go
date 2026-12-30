package main

import (
	"bytes"
	"errors"

	"encoding/json"
	"fmt"

	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

func TestRequests(t *testing.T) {
	if fmt.Sprintf("%X", start()) != "8110F18103" || fmt.Sprintf("%X", identify()) != "8210F1218024" {
		t.Fatal("request bytes")
	}
}
func TestTrial(t *testing.T) {
	for _, echo := range []bool{false, true} {
		s := &demoLine{echo: echo}
		r := newResult("test")
		var timings []time.Duration
		err := trial(s, r, func(d time.Duration) { timings = append(timings, d) })
		if err != nil || r.IDSize != 61 || r.Hardware != "IAW59FHW303" || r.Software != "18120MZ" || r.Family != "59FM3" || r.Part != "71736339" || s.sent != 2 || fmt.Sprint(timings) != "[400ms 25ms 25ms 60ms]" {
			t.Fatal(r, err)
		}
	}
}
func TestParser(t *testing.T) {
	good := frame(0xf1, 0x10, 0xc1, 0xef, 0x8f)
	ext := append([]byte{0x80, 0xf1, 0x10, 3}, good[3:6]...)
	ext = append(ext, sum(ext))
	for _, packet := range [][]byte{good, ext, append(start(), good...), append([]byte{0, 0}, good...)} {
		for i := 0; i < len(packet); i++ {
			if p, err := parse(packet[:i], start()); p != nil || err != nil {
				t.Fatal(i, p, err)
			}
		}
		if p, err := parse(packet, start()); err != nil || !bytes.Equal(p, good[3:6]) {
			t.Fatal(p, err)
		}
	}
	corrupt := bytes.Clone(good)
	corrupt[5]++
	for _, pkt := range [][]byte{corrupt, append(good, 0), frame(0x10, 0xf1, 0x81, 1, 1), frame(0xf1, 0x10, 0x7f, 0x81, 0x12), frame(0xf1, 0x10, 0xc1), {0x80, 0xf1, 0x10, 0}} {
		if _, err := parse(pkt, start()); err == nil {
			t.Fatal("accepted invalid packet", pkt)
		}
	}
	for _, pkt := range [][]byte{frame(0xf1, 0x10, 0x61, 0x80, 0), frame(0xf1, 0x10, 0x5a, 0x80, 0), frame(0xf1, 0x10, 0x7f, 0x21, 0x12)} {
		if _, err := parse(pkt, identify()); err == nil {
			t.Fatal("accepted invalid ID", pkt)
		}
	}
	if _, err := parse(good, []byte{0}); err == nil {
		t.Fatal("unknown operation")
	}
}
func TestRoutes(t *testing.T) {
	d := &desk{addr: "127.0.0.1:23456", key: "test-key"}
	for _, c := range []struct {
		path, key, origin string
		code              int
	}{
		{"/example", "test-key", "", 404}, {"/example", "", "", 403}, {"/identify", "test-key", "", 400},
		{"/identify", "test-key", "https://example.net", 403}, {"/write", "test-key", "", 404},
		{"/reference", "test-key", "", 404}, {"/review-id", "test-key", "", 400}, {"/read", "test-key", "", 404}, {"/ports", "", "", 403}} {
		w := httptest.NewRecorder()
		r := httptest.NewRequest(http.MethodPost, "http://"+d.addr+c.path, nil)
		r.Header.Set("X-Lab-Key", c.key)
		r.Header.Set("Origin", c.origin)
		d.ServeHTTP(w, r)
		if w.Code != c.code {
			t.Fatal(c, w.Code)
		}

	}
}
func TestBadPort(t *testing.T) {
	for _, s := range []string{"", "/etc/passwd", "COM1/", "tcp://127.0.0.1:80", "/dev/ttyUSB10/.."} {
		if validPort.MatchString(s) {
			t.Fatal(s)
		}
	}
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
		copy(id[11:], "IAW59FHW303")
		copy(id[23:], "18120MZ")
		copy(id[36:], "59FM3")
		copy(id[47:], "TEST DATA")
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
func TestLogReview(t *testing.T) {
	r := newResult("COM4")
	if e := trial(&demoLine{echo: true}, r, func(time.Duration) {}); e != nil {
		t.Fatal(e)
	}
	r.Hardware = "BAD INPUT"
	r.Software = "UNTRUSTED"
	body, _ := json.Marshal(r)
	v, err := reviewID(bytes.NewReader(body))
	if err != nil || v.Hardware != "IAW59FHW303" || v.Software != "18120MZ" {
		t.Fatal(err, v)
	}
	for _, bad := range []string{
		strings.Replace(string(body), "COM4", "SIMULATION", 1),
		strings.Replace(string(body), "COM4", "/etc/passwd", 1),
		string(body) + "{}",
		strings.Replace(string(body), "RX  ", "TX  ", 1),
		strings.Replace(string(body), "21 80 24", "21 80 20", 1),
		strings.Replace(string(body), "49 41 57", "49 41 56", 1),
	} {
		if _, e := reviewID(strings.NewReader(bad)); e == nil {
			t.Fatal("Bad log accepted")
		}
	}
}
