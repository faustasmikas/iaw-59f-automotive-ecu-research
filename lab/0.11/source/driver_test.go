package main

import (
	"errors"
	"net/http/httptest"
	"strings"
	"testing"
)

type rateStub struct {
	set, closed, restored int
	mode                  string
}

func (s *rateStub) checkRate(v uint32) (uint32, error) {
	s.set++
	if s.mode == "reject" && v == 62000 {
		return 0, errors.New("driver")
	}
	if s.mode == "round" && v == 62000 {
		return 61935, nil
	}
	return v, nil
}
func (s *rateStub) restore() error {
	s.restored++
	if s.mode == "restore" {
		return errors.New("restore")
	}
	return nil
}
func (s *rateStub) Close() error {
	s.closed++
	if s.mode == "close" {
		return errors.New("close")
	}
	return nil
}
func TestDriverStates(t *testing.T) {
	port := "/dev/ttyUSB1"
	if validPort.MatchString("COM2") {
		port = "COM2"
	}
	for mode, want := range map[string]string{"pass": "PASS", "round": "CHECK", "reject": "CHECK", "restore": "STOPPED", "close": "STOPPED"} {
		s := &rateStub{mode: mode}
		who := []Device{{port, "test", "0403:6001"}}
		r := checkDriver(port, who, func(p string) (driverSettings, error) { return s, nil })
		if r.Status != want || len(r.Steps) != 2 || s.restored != 1 || s.closed != 1 || s.set != 2 {
			t.Fatal(mode, r)
		}
	}
	checkDriver(port, []Device{{port, "test", "0403:0000"}}, func(p string) (driverSettings, error) { t.Fatal("unexpected port open"); return nil, nil })
}
func TestDriverGuards(t *testing.T) {
	d := &desk{addr: "127.0.0.1:1234", key: "test"}
	for _, c := range []struct {
		path, key, consent, body, bench string
		status                          int
	}{
		{"/driver-rates", "test", "", "", "", 400},
		{"/driver-rates", "test", "disconnected", "", "yes", 400},
		{"/driver-rates", "test", "disconnected", "x", "", 400},
		{"/driver-rates?speed=300", "test", "disconnected", "", "", 400},
		{"/driver-rates", "bad", "disconnected", "", "", 403},
	} {
		q := httptest.NewRequest("POST", "http://"+d.addr+c.path, strings.NewReader(c.body))
		q.Header.Set("X-Lab-Key", c.key)
		q.Header.Set("X-USB-Only", c.consent)
		q.Header.Set("X-Bench-Verified", c.bench)
		res := httptest.NewRecorder()
		d.ServeHTTP(res, q)
		if res.Code != c.status {
			t.Fatalf("%v got %d", c, res.Code)
		}
	}
}
