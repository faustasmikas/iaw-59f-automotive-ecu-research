package main

import (
	"bytes"
	"fmt"
	"time"
)

// A conservative recognizer, not a general KWP decoder. The request and
// reply labels are inferred from addresses on a single shared K-Line.
type evidence struct {
	Frames    int
	Requests  int
	Request   string
	RequestUS int64
	Reply     string
	ReplyUS   int64
	Confirmed bool
	Matches   int
}

type recognizer struct {
	evidence
	qualifier byte
	buf       []byte
	since     time.Duration
	pending   byte
	last      time.Duration
}

func (r *recognizer) accept(now time.Duration, data []byte) {
	if now-r.last > time.Second {
		r.buf = nil
	}
	r.last = now
	r.buf = append(r.buf, data...)
	for len(r.buf) > 0 {
		b := r.buf
		if b[0]&0xc0 != 0x80 {
			r.buf = b[1:]
			continue
		}
		if len(b) < 3 {
			return
		}
		fromTester := b[1] == 0x10 && b[2] == 0xf1
		if !fromTester && !(b[1] == 0xf1 && b[2] == 0x10) {
			r.buf = b[1:]
			continue
		}
		start, n := 3, int(b[0]&63)
		if n == 0 {
			if len(b) < 4 {
				return
			}
			start, n = 4, int(b[3])
			if n == 0 {
				r.buf = b[1:]
				continue
			}
		}
		end := start + n
		if len(b) <= end {
			return
		}
		var sum byte
		for _, v := range b[:end] {
			sum += v
		}
		if sum != b[end] {
			r.buf = b[1:]
			continue
		}
		r.Frames++
		r.inspect(now, fromTester, b[start:end])
		r.buf = b[end+1:]
	}
}

func (r *recognizer) inspect(now time.Duration, fromTester bool, p []byte) {
	// Keep the first full match visible while counting subsequent matches.
	if fromTester {
		r.pending = 0
		if len(p) == 2 && ((p[0] == 0x21 && p[1] == 0x80) || p[0] == 0x1a) {
			r.Requests++
			r.since = now
			r.pending = p[0]
			r.qualifier = p[1]
			if r.Confirmed {
				return
			}
			r.Request = fmt.Sprintf("%02X %02X", p[0], p[1])
			r.RequestUS = now.Microseconds()
			r.Reply = ""
			r.ReplyUS = 0
		}
		return
	}
	if r.pending == 0 || now-r.since > 3*time.Second {
		return
	}
	if len(p) == 3 && p[0] == 0x7f && p[1] == r.pending && p[2] == 0x78 {
		return
	}
	service := r.pending
	r.pending = 0
	if len(p) == 3 && p[0] == 0x7f && p[1] == service {
		if r.Confirmed {
			return
		}
		r.Reply = fmt.Sprintf("Negative reply %02X", p[2])
	} else if len(p) == 63 && p[0] == service+0x40 && p[1] == 0x80 && r.qualifier == 0x80 {
		b := p[2:]
		field := func(i, j int) string { return string(bytes.TrimRight(b[i:j], " \x00")) }
		match := field(0, 11) == "55181132" && field(11, 22) == "IAW59FHW303" &&
			field(23, 34) == "18080MZ" && field(36, 42) == "59FM3" &&
			bytes.Equal(b[42:47], []byte{0x0d, 7, 0x8f, 0x19, 0x91})
		if match {
			r.Matches++
		}
		if r.Confirmed {
			return
		}
		r.Confirmed = match
		if match {
			r.Reply = "59F.M3 HW303 · 1808-0MZ · Fiat 55181132"
		} else {
			r.Reply = "ID reply differs from the spare"
		}
	} else if !r.Confirmed && service == 0x1a && len(p) > 2 && p[0] == 0x5a && r.qualifier == p[1] {
		r.Reply = "Generic ID exchange only"
	} else {
		return
	}
	r.ReplyUS = now.Microseconds()
}
