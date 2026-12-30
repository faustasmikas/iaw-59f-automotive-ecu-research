package main

import (
	"bytes"
	"context"
	"errors"
	"net/http/httptest"
	"strings"
	"testing"
)

type echoSim struct {
	mode                     string
	data                     []byte
	rates                    []uint32
	writes, restored, closed int
}

func (s *echoSim) setupEcho(rate uint32) (uint32, error) {
	s.rates = append(s.rates, rate)
	if s.mode == "round" && len(s.rates) == 2 {
		return rate + 1, nil
	}
	if s.mode == "reject" {
		return 0, errors.New("rate")
	}
	if s.mode == "busy" {
		s.data = []byte{1}
	}
	return rate, nil
}
func (s *echoSim) Send(b []byte) error {
	s.writes++
	if len(b) != 24 || !bytes.Equal(b[:16], bytes.Repeat([]byte{0x55}, 16)) ||
		!bytes.Equal(b[16:], []byte{0x33, 0xcc, 0x55, 0xaa, 0x33, 0xcc, 0x55, 0xaa}) {
		panic("unexpected serial data")
	}
	s.data = bytes.Clone(b)
	switch s.mode {
	case "send":
		return errors.New("send")
	case "mismatch":
		s.data[9] ^= 1
	case "short":
		s.data = s.data[:10]
	case "silent":
		s.data = nil
	case "extra":
		s.data = append(s.data, 0)
	}
	return nil
}
func (s *echoSim) Receive(b []byte) (int, error) {
	if s.mode == "read" {
		return 0, errors.New("read")
	}
	n := copy(b[:4], s.data)
	s.data = s.data[n:]
	return n, nil
}
func (s *echoSim) restore() error {
	s.restored++
	if s.mode == "restore" {
		return errors.New("restore")
	}
	return nil
}
func (s *echoSim) Close() error {
	s.closed++
	if s.mode == "close" {
		return errors.New("close")
	}
	return nil
}

func TestEcho(t *testing.T) {
	port := "/dev/ttyUSB2"
	if validPort.MatchString("COM2") {
		port = "COM2"
	}
	list := []Device{{port, "FTDI", "0403:6001"}}
	for _, tc := range []struct {
		mode, last  string
		count, sent int
	}{
		{"pass", "Exact echo", 3, 3}, {"restore", "Exact echo", 3, 3}, {"close", "Exact echo", 3, 3},
		{"busy", "Unexpected data before pattern", 1, 0}, {"round", "Rate setting failed or differs", 2, 1},
		{"reject", "Rate setting failed or differs", 1, 0}, {"send", "Serial send incomplete", 1, 1},
		{"read", "Serial receive failed", 1, 0}, {"short", "Short echo", 1, 1},
		{"mismatch", "Echo differs", 1, 1}, {"extra", "Extra bytes", 1, 1}, {"silent", "No echo", 1, 1},
	} {
		s := &echoSim{mode: tc.mode}
		r := checkCable(context.Background(), port, "all", list, func(string) (echoPort, error) { return s, nil })
		if (r.Status == "PASS") != (tc.mode == "pass") || len(r.Steps) != tc.count || r.Steps[tc.count-1].Result != tc.last ||
			s.writes != tc.sent || s.restored != 1 || s.closed != 1 || r.Restored != (tc.mode != "restore") || r.Closed != (tc.mode != "close") {
			t.Fatal(tc.mode, r)
		}
		for i, rate := range s.rates {
			if rate != []uint32{10400, 38400, 62000}[i] {
				t.Fatal(s.rates)
			}
		}
	}
	bad := func(string) (echoPort, error) { t.Fatal("unexpected open"); return nil, nil }
	checkCable(context.Background(), port, "all", nil, bad)
	checkCable(context.Background(), port, "all", []Device{{port, "other", "0403:0001"}}, bad)
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	checkCable(ctx, port, "all", list, bad)
}

func TestEchoIsolation(t *testing.T) {
	d := &desk{addr: "127.0.0.1:1234", key: "test"}
	for _, c := range []struct {
		auth, body, query, bench, usb string
		code                          int
	}{
		{"", "", "", "", "", 400}, {"powered-no-ecu", "a", "", "", "", 400}, {"powered-no-ecu", "", "?rate=1", "", "", 400},
		{"powered-no-ecu", "", "", "yes", "", 400}, {"powered-no-ecu", "", "", "", "disconnected", 400},
		{"powered-no-ecu", "", "", "", "", 409},
	} {
		q := httptest.NewRequest("POST", "http://"+d.addr+"/cable-echo"+c.query, strings.NewReader(c.body))
		q.Header.Set("X-Lab-Key", d.key)
		q.Header.Set("X-Cable-Only", c.auth)
		q.Header.Set("X-Echo-Mode", "all")
		q.Header.Set("X-USB-Only", c.usb)
		q.Header.Set("X-Bench-Verified", c.bench)
		res := httptest.NewRecorder()
		d.lock.Lock()
		d.ServeHTTP(res, q)
		d.lock.Unlock()
		if res.Code != c.code {
			t.Fatal(c, res.Code)
		}
	}
}

func TestOnlyOneBurst(t *testing.T) {
	port := "/dev/ttyUSB2"
	if validPort.MatchString("COM2") {
		port = "COM2"
	}
	list := []Device{{port, "FTDI", "0403:6001"}}
	for mode, rate := range map[string]uint32{"10400": 10400, "38400": 38400, "62000": 62000} {
		s := &echoSim{mode: "pass"}
		r := checkCable(context.Background(), port, mode, list, func(string) (echoPort, error) { return s, nil })
		if r.Mode != mode || r.Status != "PASS" || len(r.Steps) != 1 || r.Steps[0].Requested != rate ||
			s.writes != 1 || len(s.rates) != 1 || s.rates[0] != rate || !r.Restored || !r.Closed {
			t.Fatal(mode, r)
		}
	}
	for _, mode := range []string{"", "fast", "9600", "38400,62000", "+62000", "all "} {
		r := checkCable(context.Background(), port, mode, list, func(string) (echoPort, error) { t.Fatal("unexpected open"); return nil, nil })
		if r.Status != "STOPPED" || len(r.Steps) != 0 {
			t.Fatal(mode, r)
		}
	}
}
