package main

// Review the first negative memory response in an already saved header report.
// This code has no serial dependency. None of the imported data authorizes a
// new read or enters a report as raw text.
import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"regexp"
)

type headerSummary struct {
	Code, Reason string
	Echo         bool
}

type savedHeader struct {
	Tool, Scope, Status, Port       string
	Events                          []flashEvent
	HeaderSHA256, CalibrationSHA256 string
}

func reviewHeader(in io.Reader) (*headerSummary, error) {
	var saved savedHeader
	invalid := errors.New("Expected a 0.5, 0.6, 0.7, 0.8, 0.8.1, 0.9, 0.10 or 0.11 header report ending at the first refused block")
	d := json.NewDecoder(in)
	if d.Decode(&saved) != nil || d.Decode(new(any)) != io.EOF ||
		(saved.Tool != "59F Lab 0.5" && saved.Tool != "59F Lab 0.6" && saved.Tool != "59F Lab 0.7" && saved.Tool != "59F Lab 0.8" && saved.Tool != "59F Lab 0.8.1" && saved.Tool != "59F Lab 0.9" && saved.Tool != "59F Lab 0.10" && saved.Tool != linkTool) || saved.Status != "error" || saved.Scope != "header" ||
		len(saved.Events) != 3 || saved.HeaderSHA256 != "" || saved.CalibrationSHA256 != "" {
		return nil, invalid
	}
	id, block, stop := saved.Events[0], saved.Events[1], saved.Events[2]
	if id.Kind != "id" || block.Kind != "block" || stop.Kind != "error" || id.ID == nil ||
		id.ID.Port != saved.Port || !regexp.MustCompile("^(COM[1-9][0-9]{0,3}|/dev/tty(USB|ACM)[0-9]+)$").MatchString(saved.Port) ||
		id.Address != "" || id.Requested != 0 || id.Code != "" || len(id.Trace) != 0 || block.Code != "" ||
		block.ID != nil || stop.ID != nil || len(stop.Trace) != 0 {
		return nil, invalid
	}
	for _, e := range saved.Events {
		if e.Total != headerSize*2 || e.Received != 0 || e.Output != nil {
			return nil, invalid
		}
		if e.Kind != "id" && (e.Stage != "Header A" || e.Address != fmt.Sprintf("0x%06X", headerStart) || e.Requested != blockSize) {
			return nil, invalid
		}
	}
	checked, err := savedID(id.ID)
	if err != nil || matchHeader(nil, checked.idRecord) != nil {
		return nil, errors.New("The saved exchanges do not verify the 1808-0MZ target")
	}
	tx := flashQuery(headerStart)
	rx, err := savedPair(block.Trace, tx)
	if err != nil {
		return nil, err
	}
	final, _, err := afterPending(rx, tx)
	if err != nil {
		return nil, invalid
	}
	_, err = parse(final, tx)
	var code refusal
	if !errors.As(err, &code) || code == 0x78 || stop.Code != fmt.Sprintf("%02X", byte(code)) {
		return nil, errors.New("Could not verify the refusal from the recorded bytes")
	}
	return &headerSummary{Code: stop.Code, Reason: refusalReason(code), Echo: bytes.HasPrefix(rx, tx)}, nil
}
