package main

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"time"
)

// Only the 65 measurement IDs with positive 1808 bench records. Preserve
// the observed width and short KWP framing. No range or user-defined ID.
var measurements = []struct {
	id    byte
	width int
}{
	{0x30, 2}, {0x31, 2}, {0x32, 2}, {0x33, 2}, {0x34, 2}, {0x35, 2}, {0x37, 2}, {0x38, 2},
	{0x39, 2}, {0x3A, 2}, {0x3B, 2}, {0x3C, 2}, {0x3D, 2}, {0x3E, 2}, {0x3F, 2}, {0x40, 2},
	{0x41, 2}, {0x42, 2}, {0x43, 2}, {0x44, 2}, {0x45, 2}, {0x46, 2}, {0x47, 2}, {0x48, 2},
	{0x49, 1}, {0x4A, 1}, {0x4B, 1}, {0x4C, 1}, {0x4D, 1}, {0x4E, 1}, {0x50, 1}, {0x51, 1},
	{0x52, 2}, {0x53, 2}, {0x54, 2}, {0x55, 2}, {0x56, 2}, {0x57, 1}, {0x58, 2}, {0x59, 1},
	{0x5A, 1}, {0x5B, 1}, {0x5C, 1}, {0x5D, 2}, {0x5E, 2}, {0x5F, 2}, {0x60, 2}, {0x61, 2},
	{0x67, 2}, {0x68, 2}, {0x6B, 2}, {0x6C, 2}, {0x6E, 1}, {0x6F, 1}, {0x70, 1}, {0x71, 3},
	{0x72, 2}, {0x73, 3}, {0x74, 1}, {0x75, 1}, {0x76, 1}, {0x77, 1}, {0x78, 1}, {0x79, 1},
	{0xA6, 11},
}

type logStep struct {
	rawData                                                             []byte // Never exported twice. Identity checks use bytes.
	Number                                                              int
	Action, Session, TX, RX, Reply, Payload, Data, Outcome, NRC, Detail string
	Sent, Echo, ChecksumOK                                              bool
	RxBytes, ReplyBytes, PayloadBytes, DataBytes, Pending               int
	OffsetMs, ElapsedMs                                                 int64
}
type sessionEvent struct {
	Kind    string
	Step    *logStep `json:",omitempty"`
	Message string   `json:",omitempty"`
}
type sessionRequest struct {
	label      string
	tx, prefix []byte
	width      int
	short      bool
}

func localRequest(id byte, width int) sessionRequest {
	tx := []byte{2, 0x21, id}
	return sessionRequest{fmt.Sprintf("Local %02X", id), append(tx, sum(tx)), []byte{0x61, id}, width, true}
}
func hexLine(data []byte) string { return fmt.Sprintf("% X", data) }

// Decode a single transaction, not arbitrary serial traffic. Preserve every
// returned byte in RX, including adapter echo and response-pending frames.
func splitReply(raw []byte, req sessionRequest, row *logStep) (bool, error) {
	tx := req.tx
	b := withoutEcho(raw, tx)
	row.Echo = bytes.HasPrefix(bytes.TrimLeft(raw, "\x00"), tx)
	row.Pending = 0
	if len(b) == 0 || bytes.HasPrefix(tx, b) {
		return false, nil
	}
	for len(b) > 0 {
		i := 1
		if b[0]&0xc0 == 0x80 {
			if len(b) < 3 {
				return false, nil
			}
			if b[1] != 0xf1 || b[2] != 0x10 {
				return false, errors.New("Wrong reply address")
			}
			i = 3
		} else if !req.short || b[0]&0xc0 != 0 {
			return false, errors.New("Wrong KWP header")
		}
		size := int(b[0] & 63)
		if size == 0 {
			if len(b) <= i {
				return false, nil
			}
			size = int(b[i])
			i++
			if size == 0 {
				return false, errors.New("Empty KWP reply")
			}
		}
		end := i + size
		if len(b) < end+1 {
			return false, nil
		}
		if sum(b[:end]) != b[end] {
			return false, errors.New("Response checksum mismatch")
		}
		p := b[i:end]
		if bytes.Equal(p, []byte{0x7f, req.prefix[0] - 0x40, 0x78}) {
			row.Pending++
			if row.Pending > 3 {
				return false, errors.New("Too many pending replies")
			}
			b = b[end+1:]
			continue
		}
		if len(b) != end+1 {
			return false, errors.New("Additional bytes after reply")
		}
		row.Reply, row.ReplyBytes, row.ChecksumOK = hexLine(b), len(b), true
		row.Payload, row.PayloadBytes = hexLine(p), len(p)
		if len(p) == 3 && p[0] == 0x7f && p[1] == req.prefix[0]-0x40 {
			row.NRC = fmt.Sprintf("%02X", p[2])
			return true, refusal(p[2])
		}
		if !bytes.HasPrefix(p, req.prefix) {
			return false, errors.New("Unexpected response service or identifier")
		}
		data := p[len(req.prefix):]
		row.rawData = bytes.Clone(data)
		row.Data, row.DataBytes = hexLine(data), len(data)
		if len(data) != req.width {
			return false, fmt.Errorf("Expected %d data bytes, received %d", req.width, len(data))
		}
		return true, nil
	}
	return false, nil
}

func receiveStep(s line, req sessionRequest, row *logStep) error {
	if err := s.Send(req.tx); err != nil {
		return err
	}
	row.Sent = true
	began := time.Now()
	end := began.Add(950 * time.Millisecond)
	var raw []byte
	defer func() { row.RX, row.RxBytes = hexLine(raw), len(raw) }()
	var chunk [300]byte
	for time.Now().Before(end) {
		n, err := s.Receive(chunk[:])
		raw = append(raw, chunk[:n]...)
		if err != nil {
			return err
		}
		if n == 0 {
			time.Sleep(time.Millisecond)
			continue
		}
		if len(raw) > 300 {
			return errors.New("Response too long")
		}
		ready, err := splitReply(raw, req, row)
		if err != nil || ready {
			return err
		}
		if row.Pending > 0 {
			end = began.Add(5 * time.Second)
		}
	}
	switch {
	case row.Pending > 0:
		return errors.New("No final response within five seconds")
	case len(raw) == 0:
		return errors.New("No ECU response")
	case row.Echo && len(withoutEcho(raw, req.tx)) == 0:
		return errors.New("Cable echo only")
	default:
		return errors.New("Incomplete response")
	}
}

func validPlan(plan string) bool {
	switch plan {
	case "header", "records", "present", "present01":
		return true
	}
	return false
}

// One fast init, one exact ID gate and one explicit normal session. Nothing
// from the request body, an imported file or a reply is sent back as a command.
func sessionRun(ctx context.Context, s line, plan string, emit func(sessionEvent) error, pause func(time.Duration)) error {
	if !validPlan(plan) {
		return errors.New("Select a fixed diagnostic test")
	}
	began := time.Now()
	s = cancellableLine{s, ctx}
	if err := fastWake(s, &Result{}, pause); err != nil {
		return err
	}
	number := 0
	active := "Not confirmed"
	var firstID []byte
	ask := func(req sessionRequest) error {
		if number > 0 {
			pause(60 * time.Millisecond)
		}
		if err := ctx.Err(); err != nil {
			return err
		}
		number++
		startAt := time.Now()
		row := logStep{Number: number, Action: req.label, Session: active, TX: hexLine(req.tx), OffsetMs: startAt.Sub(began).Milliseconds()}
		err := receiveStep(s, req, &row)
		row.ElapsedMs = time.Since(startAt).Milliseconds()
		if err == nil && bytes.Equal(req.tx, identify()) {
			if len(row.rawData) != 61 || !bytes.HasPrefix(row.rawData, targetRecord) {
				err = errors.New("ID mismatch. Expected " + targetLabel)
			} else {
				firstID = row.rawData
			}
		}
		if err == nil && req.prefix[0] == 0x5a && !bytes.Equal(row.rawData, firstID) {
			err = errors.New("The two 61-byte ID records differ")
		}
		row.Outcome = "Positive"
		if err != nil {
			row.Outcome = "Stopped"
			row.Detail = err.Error()
			if code, ok := err.(refusal); ok {
				row.Outcome = "Refused"
				row.Detail = refusalReason(code)
			}
		}
		if e := emit(sessionEvent{Kind: "exchange", Step: &row}); e != nil {
			return e
		}
		if err != nil {
			return err
		}
		if req.prefix[0] == 0x50 {
			active = "81 confirmed"
		}
		return nil
	}
	for _, req := range []sessionRequest{
		{"Start communication", start(), []byte{0xc1}, 2, false},
		{"Verify spare", identify(), []byte{0x61, 0x80}, 61, false},
		{"Start session 81", frame(0x10, 0xf1, 0x10, 0x81), []byte{0x50, 0x81}, 0, false},
	} {
		if err := ask(req); err != nil {
			return err
		}
	}
	if plan == "header" {
		return ask(sessionRequest{"Header · 32 bytes", flashQuery(headerStart), []byte{0x63}, blockSize, false})
	}
	plain := sessionRequest{"Tester present", frame(0x10, 0xf1, 0x3e), []byte{0x7e}, 0, false}
	if plan == "present01" {
		pause(1940 * time.Millisecond)
		err := ask(sessionRequest{"Tester present 01", frame(0x10, 0xf1, 0x3e, 1), []byte{0x7e}, 0, false})
		if err == refusal(0x12) {
			return ask(plain)
		}
		return err
	}
	if err := ask(sessionRequest{"Compare ID", frame(0x10, 0xf1, 0x1a, 0x80), []byte{0x5a, 0x80}, 61, false}); err != nil {
		return err
	}
	if plan == "present" {
		for i := 0; i < 2; i++ {
			pause(1940 * time.Millisecond)
			if err := ask(plain); err != nil {
				return err
			}
		}
		return nil
	}
	last := time.Now()
	for _, m := range measurements {
		if time.Since(last) >= 1940*time.Millisecond {
			if err := ask(plain); err != nil {
				return err
			}
			last = time.Now()
		}
		err := ask(localRequest(m.id, m.width))
		if err != nil && err != refusal(0x12) && err != refusal(0x22) {
			return err
		}
	}
	return nil
}

func streamSession(w http.ResponseWriter, q *http.Request, port string) {
	ctx, cancel := context.WithTimeout(q.Context(), 20*time.Second)
	defer cancel()
	rc := http.NewResponseController(w)
	if err := rc.SetWriteDeadline(time.Now().Add(24 * time.Second)); err != nil {
		http.Error(w, "Streaming unavailable", 500)
		return
	}
	w.Header().Set("Content-Type", "application/x-ndjson")
	enc := json.NewEncoder(w)
	emit := func(v sessionEvent) error {
		if err := enc.Encode(v); err != nil {
			return err
		}
		return rc.Flush()
	}
	s, err := openPort(port)
	if err == nil {
		err = sessionRun(ctx, s, q.Header.Get("X-Session-Plan"), emit, time.Sleep)
		if closeErr := s.Close(); err == nil {
			err = closeErr
		}
	}
	if err != nil {
		msg := err.Error()
		if code, ok := err.(refusal); ok {
			msg = fmt.Sprintf("NRC %02X · %s", byte(code), refusalReason(code))
		}
		emit(sessionEvent{Kind: "stopped", Message: msg})
		return
	}
	emit(sessionEvent{Kind: "done", Message: "Finished the selected requests"})
}
