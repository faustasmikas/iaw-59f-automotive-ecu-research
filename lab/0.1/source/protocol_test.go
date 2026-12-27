package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"io"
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
	if fmt.Sprintf("%x", sha256.Sum256(reference)) != "7b8161b0187d2e5478d73c1e828f3677dce9b3cd03c3bd4e0851fe7d98b1f983" {
		t.Fatal("M3 image hash")
	}
}
func TestTrial(t *testing.T) {
	for _, echo := range []bool{false, true} {
		s := &demoLine{echo: echo}
		r := newResult("test")
		var timings []time.Duration
		err := trial(s, r, func(d time.Duration) { timings = append(timings, d) })
		if err != nil || r.IDSize != 61 || r.Software != "18120MZ" || r.Family != "59FM3" || r.Part != "71736339" || s.sent != 2 || fmt.Sprint(timings) != "[400ms 25ms 25ms 60ms]" {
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
		{"/example", "test-key", "", 200}, {"/example", "", "", 403}, {"/identify", "test-key", "", 400},
		{"/identify", "test-key", "https://example.net", 403}, {"/write", "test-key", "", 404},
		{"/reference", "test-key", "", 200}, {"/ports", "", "", 403}} {
		w := httptest.NewRecorder()
		r := httptest.NewRequest(http.MethodPost, "http://"+d.addr+c.path, nil)
		r.Header.Set("X-Lab-Key", c.key)
		r.Header.Set("Origin", c.origin)
		d.ServeHTTP(w, r)
		if w.Code != c.code {
			t.Fatal(c, w.Code)
		}
		if c.code == 200 && c.path == "/example" {
			var v Result
			if e := json.Unmarshal(w.Body.Bytes(), &v); e != nil || !strings.Contains(v.Text, "SIMULATION") {
				t.Fatal(e, v)
			}
		}
		if c.code == 200 && c.path == "/reference" {
			data, _ := io.ReadAll(w.Body)
			if !bytes.Equal(data, reference) {
				t.Fatal("reference changed")
			}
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
