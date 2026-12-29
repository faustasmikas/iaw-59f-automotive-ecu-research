package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"time"
)

func refusalReason(code refusal) string {
	reason := map[refusal]string{
		0x11: "Service unsupported in this session",
		0x12: "Subfunction unsupported or request format rejected",
		0x21: "ECU busy",
		0x22: "Conditions or request sequence rejected",
		0x31: "Request outside the accepted range",
		0x33: "Access denied",
		0x80: "Service option unsupported in this session",
	}[code]
	if reason == "" {
		reason = "Negative response"
	}
	return reason
}

func failure(progress flashEvent, err error) flashEvent {
	progress.Kind = "error"
	progress.Time = time.Now().UTC().Format(time.RFC3339Nano)
	progress.Message = err.Error()
	var code refusal
	if errors.As(err, &code) {
		progress.Code = fmt.Sprintf("%02X", byte(code))
		reason := refusalReason(code)
		progress.Message = fmt.Sprintf("ECU code %02X · %s. Stopped without retrying", byte(code), reason)
	}
	return progress
}

func streamFlash(w http.ResponseWriter, q *http.Request, port string, prior *flashCheck) *flashCheck {
	scope := q.Header.Get("X-Flash-Scope")
	if q.Header.Get("X-Bench-Verified") != "yes" || (scope != "header" && scope != "calibration") ||
		q.ContentLength != 0 || len(q.TransferEncoding) != 0 || q.URL.RawQuery != "" {
		http.Error(w, "Confirm the bench setup and select a fixed read plan", http.StatusBadRequest)
		return nil
	}
	if scope == "calibration" && !prior.valid(port, time.Now()) {
		http.Error(w, "Run a new header check on this port first", http.StatusConflict)
		return nil
	}
	budget := 15 * time.Second
	if scope == "calibration" {
		budget = 10 * time.Minute
	}
	ctx, cancel := context.WithTimeout(q.Context(), budget)
	defer cancel()
	rc := http.NewResponseController(w)
	if err := rc.SetWriteDeadline(time.Now().Add(budget + 5*time.Second)); err != nil {
		http.Error(w, "This server cannot stream a bounded read", http.StatusInternalServerError)
		return nil
	}
	w.Header().Set("Content-Type", "application/x-ndjson")
	enc := json.NewEncoder(w)
	session := &flashSession{ctx: ctx, pause: time.Sleep, progress: flashEvent{Stage: "Open serial port"}}
	session.emit = func(v flashEvent) error {
		if err := enc.Encode(v); err != nil {
			return err
		}
		return rc.Flush()
	}
	var next *flashCheck
	var result *flashOutput
	wire, err := openPort(port)
	if err == nil {
		session.wire = wire
		// Always close before the terminal event, including on an aborted
		// connection. No output is released if closing the port fails.
		func() {
			defer func() {
				if e := wire.Close(); err == nil && e != nil {
					err = e
				}
			}()
			next, result, err = session.run(port, scope, prior)
		}()
	}
	if err == nil {
		err = ctx.Err()
	}
	if err != nil {
		_ = session.emit(failure(session.progress, err))
		return nil
	}
	v := session.progress
	v.Kind, v.Stage, v.Address, v.Requested = "complete", "Both passes matched", "", 0
	v.Time = time.Now().UTC().Format(time.RFC3339Nano)
	v.Output = result
	if session.emit(v) != nil {
		return nil
	}
	return next
}
