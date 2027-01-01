package main

import (
	"fmt"
	"net/http/httptest"
	"runtime"
	"strings"
	"testing"
)

func encoded(s string) string { return fmt.Sprintf("%s*%04X", s, lineCRC(s)) }
func TestLoggerPackets(t *testing.T) {
	if lineCRC("123456789") != 0x31C3 {
		t.Fatal("CRC-16/XMODEM")
	}
	for _, s := range []string{"L1,S,20,33200,ABC01234,50,1,2,3,OK,PULSE",
		"L1,F,4,50,1FFFFFFF,X,1,20", "L1,F,6,60,7FF,SR,8,", "L1,F,7,70,0,XR,0,", "L1,K,2,100,DD,S,7,00140000000000"} {
		if _, ok := parsePacket(encoded(s)); !ok {
			t.Fatal(s)
		}
	}
	for _, s := range []string{"L1,S,0,8,FFFF,50,0,0,0,OK,TWAI", "L1,F,0,0,DD,S,1,00", "L1,F,2,9,800,S,0,",
		"L1,A,2,8,DD,X,1,00", "L1,K,2,8,DD,S,1,GG", "L1,F,2,8,DD,SR,1,00",
		"L1,F,2,8,DD,S,9,000000000000000000", "L1,F,2,8,DD,S,7,00", "L1,F,2,8,20000000,X,0,",
		"L1,S,2,8,00ABCDEF,500,0,0,0,OK,TWAI", "L1,F,2,8,DD,S,0,,", "junk"} {
		if _, ok := parsePacket(encoded(s)); ok {
			t.Fatal(s)
		}
	}
	var l lineBuffer
	n, bad := 0, 0
	sample := encoded("L1,A,1,2540,DD,S,7,00140000000000")
	for _, a := range []byte(strings.Repeat("X", 1000) + "\n" + sample + "\r\n" + strings.Replace(sample, "2540", "2541", 1) + "\n") {
		err := l.feed([]byte{a}, func(p packet, ok bool) error {
			if !ok {
				bad++
				return nil
			}
			n++
			if p.id != "0DD" || !strings.Contains(candidate(p), "raw 0") || p.kind != "A" {
				t.Fatal(p)
			}
			p.format = "X"
			if candidate(p) != "" {
				t.Fatal("extended lookalike")
			}
			return nil
		})
		if err != nil {
			t.Fatal(err)
		}
	}
	if n != 1 || bad != 2 {
		t.Fatal(n, bad)
	}
}
func TestLoggerSequence(t *testing.T) {
	b := packet{kind: "S", boot: "00ABC123", mode: "PULSE", state: "OK", seq: 5, us: 100, rate: 50}
	var s streamState
	check := func(p packet, want uint64, fail bool) {
		gap, e := s.track(p)
		if (e != nil) != fail || gap != want {
			t.Fatal(gap, e)
		}
	}
	check(b, 0, false)
	b.seq = 8
	b.us = 200
	check(b, 3, false)
	p := packet{kind: "A", seq: 9, us: 210}
	check(p, 0, false)
	check(p, 0, true)
	p.seq = 12
	p.us = 220
	check(p, 2, false)
	b.seq = 12
	b.us = 240
	check(b, 0, false)
	b.boot = "00ABC122"
	check(b, 0, true)
	b.boot = "00ABC123"
	b.state = "FAULT"
	check(b, 0, true)
	p.seq = 13
	p.us = 12
	check(p, 0, true)
	p.us = 250
	p.kind = "F"
	check(p, 0, true)
}
func TestLoggerPortsAndAPI(t *testing.T) {
	a, b := "/dev/ttyACM4", "/dev/ttyUSB3"
	if runtime.GOOS == "windows" {
		a, b = "COM4", "COM3"
	}
	list := []Device{{a, "S3", "303A:1001"}, {b, "FTDI", "0403:6001"}}
	if !capturePorts(list, a, b) || !capturePorts(list, a, "") || capturePorts(list, a, a) || capturePorts(list, b, a) || capturePorts(list, b, "") || capturePorts(list, "other", b) {
		t.Fatal("USB assignment")
	}
	d := desk{key: "secret", addr: "127.0.0.1:8000"}
	for _, c := range []struct {
		path, key, body string
		status          int
	}{
		{"/capture-status", "wrong", "", 403}, {"/capture", "secret", "", 400},
		{"/capture-stop?x=1", "secret", "", 400}, {"/capture", "secret", "extra", 400},
		{"/capture-status", "secret", "", 200},
	} {
		r := httptest.NewRequest("POST", "http://"+d.addr+c.path, strings.NewReader(c.body))
		r.Header.Set("X-Lab-Key", c.key)
		w := httptest.NewRecorder()
		d.ServeHTTP(w, r)
		if w.Code != c.status || d.capture != nil {
			t.Fatal(c, w.Code)
		}
	}
}
