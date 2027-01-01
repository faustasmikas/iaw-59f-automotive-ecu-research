package main

import (
	"bytes"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"regexp"
	"strings"
	"time"
)

// Re-check a saved ID response entirely offline. No field from the log reaches the serial port.
func reviewID(in io.Reader) (*Result, error) {
	var saved Result
	invalid := errors.New("Expected a complete 59F Lab cable ID log with two valid responses")
	dec := json.NewDecoder(in)
	if dec.Decode(&saved) != nil || dec.Decode(new(any)) != io.EOF {
		return nil, invalid
	}
	if saved.Port == "SIMULATION" || strings.Contains(saved.Text, "SIMULATION") {
		return nil, errors.New("Simulation record rejected")
	}
	if saved.Error != "" || len(saved.Trace) != 4 || !regexp.MustCompile(`^(COM[1-9][0-9]{0,3}|/dev/tty(USB|ACM)[0-9]+)$`).MatchString(saved.Port) {
		return nil, invalid
	}
	if _, err := time.Parse(time.RFC3339, saved.Time); err != nil {
		return nil, invalid
	}
	return savedID(&saved)
}

// Require the byte-for-byte outgoing frame and one strictly formatted RX line.
func savedPair(trace []string, tx []byte) ([]byte, error) {
	invalid := errors.New("Unrecognized request or incomplete trace")
	if len(trace) != 2 {
		return nil, invalid
	}
	for j, direction := range []string{"TX", "RX"} {
		f := strings.Fields(trace[j])
		if len(f) < 2 || len(f) > 291 || f[0] != direction {
			return nil, invalid
		}
		for _, v := range f[1:] {
			if len(v) != 2 {
				return nil, invalid
			}
		}
		data, e := hex.DecodeString(strings.Join(f[1:], ""))
		if e != nil {
			return nil, invalid
		}
		if j == 1 {
			return data, nil
		}
		if !bytes.Equal(data, tx) {
			return nil, invalid
		}
	}
	return nil, invalid
}

func savedID(saved *Result) (*Result, error) {
	invalid := errors.New("Missing or invalid ECU identification exchange")
	if saved == nil || saved.Error != "" || len(saved.Trace) != 4 {
		return nil, invalid
	}
	r := &Result{Time: saved.Time, Port: saved.Port, Stage: "Saved ID response", Trace: saved.Trace}
	for i, tx := range [][]byte{start(), identify()} {
		rx, e := savedPair(saved.Trace[i*2:i*2+2], tx)
		if e != nil {
			return nil, invalid
		}
		p, e := parse(rx, tx)
		if e != nil || p == nil {
			return nil, invalid
		}
		if i == 1 {
			if bytes.Contains(p, []byte("SIMULATION")) || bytes.Contains(p, []byte("DEMOHW")) {
				return nil, errors.New("Simulation response rejected")
			}
			decode(r, p)
		}
	}
	return r, nil
}
