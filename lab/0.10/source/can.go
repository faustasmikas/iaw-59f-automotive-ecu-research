package main

import (
	"encoding/hex"
	"errors"
	"fmt"
	"strconv"
	"strings"
)

// USB serial is independent from K-Line. Only complete, validated lines enter
// the log. This is a transport integrity check, separate from the CAN CRC.
func lineCRC(s string) uint16 {
	var c uint16
	for i := 0; i < len(s); i++ {
		c ^= uint16(s[i]) << 8
		for j := 0; j < 8; j++ {
			if c&0x8000 != 0 {
				c = c<<1 ^ 0x1021
			} else {
				c <<= 1
			}
		}
	}
	return c
}

type packet struct {
	kind, boot, mode, state, id, format, data string
	seq, us, missed, overrun, issues          uint64
	rate, dlc                                 int
}

func parsePacket(s string) (p packet, ok bool) {
	body, check, found := strings.Cut(s, "*")
	if !found || len(s) > 150 || len(check) != 4 {
		return
	}
	sum, e := strconv.ParseUint(check, 16, 16)
	if e != nil || uint16(sum) != lineCRC(body) {
		return
	}
	v := strings.Split(body, ",")
	if len(v) < 8 || v[0] != "L1" {
		return
	}
	clean := true
	num := func(i, bits int) uint64 {
		value, err := strconv.ParseUint(v[i], 10, bits)
		if err != nil {
			clean = false
		}
		return value
	}
	p.kind = v[1]
	p.seq = num(2, 64)
	p.us = num(3, 63)
	switch p.kind {
	case "S":
		if len(v) != 11 || len(v[4]) != 8 {
			return
		}
		if _, err := strconv.ParseUint(v[4], 16, 32); err != nil {
			return
		}
		p.boot = v[4]
		p.rate = int(num(5, 16))
		p.missed = num(6, 32)
		p.overrun = num(7, 32)
		p.issues = num(8, 32)
		p.state = v[9]
		p.mode = v[10]
		if (p.rate != 50 && p.rate != 100) || (p.state != "OK" && p.state != "FAULT") || (p.mode != "TWAI" && p.mode != "PULSE") {
			return
		}
	case "F", "A", "K":
		if len(v) != 8 || p.seq == 0 {
			return
		}
		p.format = v[5]
		p.dlc = int(num(6, 8))
		if p.dlc > 8 || (p.kind != "F" && p.format != "S") {
			return
		}
		n := 11
		switch p.format {
		case "S", "SR":
		case "X", "XR":
			n = 29
		default:
			return
		}
		id, err := strconv.ParseUint(v[4], 16, n)
		if err != nil {
			return
		}
		p.id = fmt.Sprintf("%03X", id)
		size := p.dlc
		if strings.HasSuffix(p.format, "R") {
			size = 0
		}
		if len(v[7]) != 2*size {
			return
		}
		if _, err := hex.DecodeString(v[7]); err != nil {
			return
		}
		p.data = strings.ToUpper(v[7])
	default:
		return
	}
	return p, clean
}

type lineBuffer struct {
	data     [152]byte
	n        int
	overflow bool
}

func (b *lineBuffer) feed(chunk []byte, accept func(packet, bool) error) error {
	for _, c := range chunk {
		if c == '\n' {
			p, ok := parsePacket(strings.TrimSuffix(string(b.data[:b.n]), "\r"))
			ok = ok && !b.overflow
			b.n = 0
			b.overflow = false
			if err := accept(p, ok); err != nil {
				return err
			}
		} else if b.n < len(b.data) {
			b.data[b.n] = c
			b.n++
		} else {
			b.overflow = true
		}
	}
	return nil
}

// Status reports contain the count up to the previous frame. Count a gap
// once, even if a dropped line is followed by a heartbeat before any data.
type streamState struct {
	first, last packet
	seq, us     uint64
}

func (s *streamState) track(p packet) (uint64, error) {
	if p.kind == "S" && p.state != "OK" {
		return 0, errors.New("S3 receiver fault. Check the build and GPIO allocation")
	}
	if s.first.boot == "" {
		if p.kind != "S" {
			return 0, errors.New("Missing logger identity")
		}
		s.first = p
		s.last = p
		s.us = p.us
		s.seq = p.seq
		return 0, nil
	}
	if p.us < s.us || p.seq < s.seq || (p.kind != "S" && p.seq == s.seq) {
		return 0, errors.New("S3 restarted or sequence went backwards")
	}
	gap := p.seq - s.seq
	if p.kind == "S" {
		if p.boot != s.first.boot || p.mode != s.first.mode || p.rate != s.first.rate || p.missed < s.last.missed || p.overrun < s.last.overrun || p.issues < s.last.issues {
			return 0, errors.New("S3 configuration, boot ID or counters changed")
		}
		s.last = p
	} else {
		if (s.first.mode == "TWAI") != (p.kind == "F") {
			return 0, errors.New("Frame type inconsistent with receiver mode")
		}
		gap--
	}
	s.seq = p.seq
	s.us = p.us
	return gap, nil
}
func candidate(p packet) string {
	if p.format != "S" {
		return ""
	}
	b, _ := hex.DecodeString(p.data)
	switch {
	case p.id == "0DD" && len(b) == 7:
		t := fmt.Sprintf("%d °C", int(b[2])-40)
		if b[2] == 0 {
			t = "raw 0 (possible fallback)"
		}
		return fmt.Sprintf("Coolant %s · flag %d · RPM bin %d (may be stale)", t, (b[1]>>2)&1, int(b[6])*32)
	case p.id == "0E5" && len(b) == 4:
		return fmt.Sprintf("Speed %.1f km/h · flag %d · count %d", float64(int(b[0])*256+int(b[1]))/10, b[2]>>7, b[3])
	case p.id == "0F0" && len(b) == 8:
		return fmt.Sprintf("Fuel input %d raw · flag %d", b[5], b[4]&1)
	}
	return ""
}
