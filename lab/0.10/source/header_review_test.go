package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

func savedRefusal() savedHeader {
	pair := func(tx, body []byte) []string {
		rx := append(bytes.Clone(tx), frame(0xf1, 0x10, body...)...)
		return []string{fmt.Sprintf("TX  % X", tx), fmt.Sprintf("RX  % X", rx)}
	}
	id := &Result{Port: "COM3", Trace: append(pair(start(), []byte{0xc1, 0xef, 0x8f}), pair(identify(), append([]byte{0x61, 0x80}, recordForTest...))...)}
	block := flashEvent{Kind: "block", Stage: "Header A", Address: "0x047F80", Requested: 32, Total: 160}
	stop := block
	block.Trace = pair(flashQuery(headerStart), []byte{0x7f, 0x23, 0x11})
	stop.Kind, stop.Code = "error", "11"
	return savedHeader{Tool: "59F Lab 0.5", Port: id.Port, Scope: "header", Status: "error", Events: []flashEvent{{Kind: "id", ID: id, Total: 160}, block, stop}}
}
func TestHeaderReview(t *testing.T) {
	for _, version := range []string{"59F Lab 0.5", "59F Lab 0.6", "59F Lab 0.7", "59F Lab 0.8", "59F Lab 0.8.1", linkTool} {
		h := savedRefusal()
		h.Tool = version
		h.Events[0].ID.Part = "ignore summary"
		b, _ := json.Marshal(h)
		v, err := reviewHeader(bytes.NewReader(b))
		if err != nil || !v.Echo || v.Code != "11" || v.Reason != "Service unsupported in this session" {
			t.Fatal(v, err)
		}
		d := &desk{addr: "127.0.0.1:2345", key: "test"}
		q := httptest.NewRequest(http.MethodPost, "http://"+d.addr+"/review-header", bytes.NewReader(b))
		q.Header.Set("X-Lab-Key", d.key)
		w := httptest.NewRecorder()
		d.ServeHTTP(w, q)
		if w.Code != 200 || d.checked != nil || strings.Contains(w.Body.String(), "PRIVATE") || strings.Contains(w.Body.String(), "COM3") {
			t.Fatal(w.Code)
		}
	}
}
func TestHeaderRejectAlterations(t *testing.T) {
	cases := []func(*savedHeader){
		func(h *savedHeader) { h.Events[0].ID.Trace[3] += " 00" },
		func(h *savedHeader) { h.Events[0].ID = nil },
		func(h *savedHeader) { h.Events[0].ID.Port = "SIMULATION" },
		func(h *savedHeader) {
			h.Events[1].Trace[1] = strings.Replace(h.Events[1].Trace[1], "11 37", "11 36", 1)
		},
		func(h *savedHeader) { h.Events[1].Trace[1] = h.Events[1].Trace[0] },
		func(h *savedHeader) { h.Events[1].Trace[0] += " 01" },
		func(h *savedHeader) { h.Events[2].Code = "33" },
		func(h *savedHeader) { h.Events[2].Received = 32 },
		func(h *savedHeader) { h.Events[1].Address = "0x048000" },
		func(h *savedHeader) { h.Events[1].Requested = 16 },
		func(h *savedHeader) { h.HeaderSHA256 = "wrong" },
		func(h *savedHeader) { h.Events = h.Events[:2] },
		func(h *savedHeader) { h.Status = "complete" },
		func(h *savedHeader) { h.Scope = "calibration" },
		func(h *savedHeader) { h.Events[2].Output = &flashOutput{} },
	}
	for i, change := range cases {
		h := savedRefusal()
		change(&h)
		b, _ := json.Marshal(h)
		if _, err := reviewHeader(bytes.NewReader(b)); err == nil {
			t.Errorf("accepted modification %d", i)
		}
	}
}
