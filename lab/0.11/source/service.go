package main

import (
	"bytes"
	"context"
	"crypto/rand"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"reflect"
	"time"
)

// Disabled by default. Names and wire constants are paired here, never
// assembled from client bytes. See Diagnostics.md for evidence and limits.
type operation struct {
	Key, Kind, Name, Warning string
	id                       byte
}

var operations = []operation{
	{"clear", "faults", "Clear all ECU faults", "Clears stored diagnostic evidence. Freeze frames and readiness may be lost. Active faults can return immediately.", 0},
	{"inj1", "actuators", "Injector 1", "Disconnect all fuel and ignition hardware. Observe the output with a suitable test load.", 8},
	{"inj2", "actuators", "Injector 2", "Use a test load only. No fuel or ignition hardware.", 9},
	{"inj3", "actuators", "Injector 3", "Use a test load only. No fuel or ignition hardware.", 10},
	{"inj4", "actuators", "Injector 4", "Use a test load only. No fuel or ignition hardware.", 11},
	{"coil1", "actuators", "Coil 1", "High voltage hazard. Disconnect ignition coils. Use a protected low-voltage test load.", 2},
	{"coil2", "actuators", "Coil 2", "High voltage hazard. Disconnect ignition coils. Use a protected low-voltage test load.", 3},
	{"front", "actuators", "Lambda heater · front", "Paired heater driver. Verify the connector independently.", 14},
	{"rear", "actuators", "Lambda heater · rear", "Paired heater driver. Verify the connector independently.", 15},
	{"fan1", "actuators", "Fan · first speed", "Relay output. Isolate fan power. Keep clear of blades.", 12},
	{"fan2", "actuators", "Fan · second speed", "Relay output. Isolate fan power. Keep clear of blades.", 13},
	{"idle", "actuators", "Idle stepper", "The firmware applies additional state checks. Keep the motor disconnected.", 4},
	{"purge", "actuators", "EVAP purge", "PWM driver. Isolate the fuel system.", 16},
	{"pump", "actuators", "Fuel pump relay", "Remove the pump fuse or disconnect pump power. Use a test load only.", 5},
	{"tach", "actuators", "RPM counter", "May use a network output. No dial movement is expected on a bare ECU.", 6},
	{"ac", "actuators", "A/C compressor relay", "Disconnect the compressor and relay load.", 1},
	{"temp", "actuators", "Engine temperature light", "Firmware inference. The instrument cluster or network may be required.", 20},
	{"mil", "actuators", "Failure indicator light", "MIL request. A physical lamp may require the instrument cluster.", 17},
	{"adaptive", "adjustments", "Self-adaptation reset", "Erases learned values, including the phonic-wheel data path. Relearning may be necessary. Never use as a routine fault clear.", 0x7e},
	{"phonic", "adjustments", "Phonic wheel learn reset", "Erases wheel learning. MIL may flash and P1300 may appear until relearned on an engine. A bare ECU cannot relearn it.", 0x7d},
}

func lookupAction(key string) (operation, bool) {
	for _, op := range operations {
		if op.Key == key {
			return op, true
		}
	}
	return operation{}, false
}
func (op operation) phrase() string {
	return map[string]string{"faults": "CLEAR DTC", "actuators": "TEST OUTPUT", "adjustments": "RESET LEARNING"}[op.Kind]
}

type serviceResult struct {
	Tool, At, Port, Action, Stage, Error                                         string
	ID                                                                           *Result
	Before, After                                                                []fault
	RPM, Speed, Decivolts, State                                                 int
	Attempted, Acknowledged, ReleaseAttempted, ReleaseAcknowledged, VerifiedScan bool
	Trace                                                                        []string
}
type approval struct {
	token, port string
	op          operation
	expires     time.Time
	identity    []byte
	before      []fault
}

func (a *approval) valid(now time.Time, port string, op operation, token string) bool {
	return a != nil && now.Before(a.expires) && port == a.port && op == a.op && token != "" && token == a.token
}

type serviceReply struct {
	Report serviceResult
	Ticket string `json:",omitempty"`
}

func (r *serviceResult) scan(s line) ([]fault, error) {
	log := &Result{}
	p, err := exchange(s, faultQuery(), log)
	r.Trace = append(r.Trace, log.Trace...)
	if err != nil {
		return nil, err
	}
	return faultList(p)
}
func (r *serviceResult) check(ctx context.Context, s line, sleep func(time.Duration)) error {
	r.Stage = "Verify 18080MZ and normal session"
	r.ID = newResult(r.Port)
	if err := normal(ctx, s, r.ID, sleep); err != nil {
		return err
	}
	r.Stage = "Read fault memory"
	sleep(60 * time.Millisecond)
	f, err := r.scan(s)
	if err != nil {
		return err
	}
	r.Before = f
	r.Stage = "Verify stationary ECU and voltage"
	for _, v := range []struct {
		id  byte
		out *int
	}{{0x3c, &r.Decivolts}, {0x57, &r.State}, {0x53, &r.Speed}, {0x30, &r.RPM}} {
		sleep(60 * time.Millisecond)
		trace := &Result{}
		p, e := getRecord(s, readBlock{v.id, []byte{v.id}}, trace)
		r.Trace = append(r.Trace, trace.Trace...)
		if e != nil {
			return e
		}
		if len(p) == 1 {
			*v.out = int(p[0])
		} else {
			*v.out = word16(p)
		}
	}
	if r.RPM != 0 || r.Speed != 0 || r.State != 2 || r.Decivolts < 115 || r.Decivolts > 145 {
		return errors.New("Requires zero RPM, zero speed, bench state 02 and reported 11.5–14.5 V")
	}
	r.Stage = "Checked · no action sent"
	return nil
}

// Send a single fixed operation and require its exact full positive echo.
// A missing reply is an unknown physical outcome. No retries.
func (r *serviceResult) command(s line, op operation, release bool) error {
	supported, ok := lookupAction(op.Key)
	if !ok || supported != op || release && op.Kind != "actuators" {
		return errors.New("Unsupported action")
	}
	sid, id, mode := byte(0x30), op.id, byte(7)
	switch op.Kind {
	case "faults":
		sid, id, mode = 0x14, 0xff, 0
	case "adjustments":
		mode = 4
	case "actuators":
		if release {
			mode = 0
		}
	}
	req := sessionRequest{op.Name, frame(0x10, 0xf1, sid, id, mode), []byte{sid + 0x40, id, mode}, 0, false}
	row := logStep{}
	e := receiveStep(s, req, &row)
	r.Trace = append(r.Trace, "TX request  "+hexLine(req.tx), fmt.Sprintf("Driver sent %t", row.Sent), "RX  "+row.RX)
	return e
}
func (r *serviceResult) perform(ctx context.Context, s line, op operation, a *approval, sleep func(time.Duration), hold func(context.Context, time.Duration) error) error {
	if err := r.check(ctx, cancellableLine{s, ctx}, sleep); err != nil {
		return err
	}
	if a == nil {
		return nil
	}
	if !bytes.Equal(a.identity, r.ID.idRecord) || !reflect.DeepEqual(a.before, r.Before) {
		return errors.New("Identity or faults changed. Review a new check")
	}
	sleep(60 * time.Millisecond)
	if err := ctx.Err(); err != nil {
		return err
	}
	if !a.valid(time.Now(), r.Port, op, a.token) {
		return errors.New("Check expired or changed")
	}
	r.Stage = "Action attempted · outcome unknown"
	r.Attempted = true
	// Once sent, finish the reply even on cancellation so it cannot be mistaken for a release acknowledgement.
	err := r.command(s, op, false)
	r.Acknowledged = err == nil
	var nrc refusal
	if errors.As(err, &nrc) {
		r.Stage = "ECU declined the action"
		return err
	}
	if op.Kind == "actuators" {
		// Use the original port for release even when the browser cancels or
		// an acknowledgement was lost. Never resend the start command.
		if err == nil {
			_ = hold(ctx, 2200*time.Millisecond)
		}
		sleep(60 * time.Millisecond)
		r.ReleaseAttempted = true
		stopErr := r.command(s, op, true)
		r.ReleaseAcknowledged = stopErr == nil
		if stopErr != nil {
			r.Stage = "Release unconfirmed"
			return fmt.Errorf("Cut bench power now. Release failed (%v)", stopErr)
		}
		if err != nil {
			return fmt.Errorf("Release acknowledged. Initial result unknown (%w). Verify output is off", err)
		}
		r.Stage = "Start and release acknowledged · verify output is off"
		return nil
	}
	if err != nil {
		return fmt.Errorf("Outcome unknown. Do not retry automatically. %w", err)
	}
	r.Stage = "Action acknowledged · follow-up scan incomplete"
	sleep(250 * time.Millisecond)
	r.After, err = r.scan(cancellableLine{s, ctx})
	if err != nil {
		return err
	}
	r.VerifiedScan = true
	if op.Kind == "faults" {
		r.Stage = fmt.Sprintf("Clear acknowledged · %d fault entries on recheck", len(r.After))
	} else {
		r.Stage = "Reset acknowledged · learned values and completion unverified"
	}
	return nil
}

func (d *desk) serviceHTTP(w http.ResponseWriter, q *http.Request) {
	if !d.lock.TryLock() {
		http.Error(w, "Port busy", 409)
		return
	}
	defer d.lock.Unlock()
	a := d.ticket
	d.ticket = nil
	d.checked = nil
	h := q.Header.Get
	run := q.URL.Path == "/run-service"
	op, ok := lookupAction(h("X-Action"))
	port := h("X-Port")
	for _, k := range []string{"X-Port", "X-Bench-Verified", "X-Action", "X-Approval", "X-Confirm", "X-Isolated"} {
		if len(q.Header.Values(k)) > 1 {
			http.Error(w, "Duplicate control header", 400)
			return
		}
	}
	if !ok || !validPort.MatchString(port) || h("X-Bench-Verified") != "yes" || h("X-Cable-Only") != "" || h("X-USB-Only") != "" ||
		q.ContentLength != 0 || len(q.TransferEncoding) > 0 || q.URL.RawQuery != "" {
		http.Error(w, "Confirm the isolated ECU, port and one fixed action", 400)
		return
	}
	if run {
		if !a.valid(time.Now(), port, op, h("X-Approval")) || h("X-Confirm") != op.phrase() || h("X-Isolated") != "loads-disconnected" {
			http.Error(w, "Expired or missing confirmation. Run a fresh check.", 409)
			return
		}
	} else {
		if h("X-Approval") != "" || h("X-Confirm") != "" {
			http.Error(w, "Check only", 400)
			return
		}
		a = nil
	}
	found := false
	for _, v := range devices() {
		if v.Port == port && v.USB == "0403:6001" {
			found = true
		}
	}
	if !found {
		http.Error(w, "Select the FTDI KKL port", 400)
		return
	}
	rc := http.NewResponseController(w)
	if err := rc.SetWriteDeadline(time.Now().Add(45 * time.Second)); err != nil {
		http.Error(w, "No bounded connection", 500)
		return
	}
	ctx, cancel := context.WithTimeout(q.Context(), 30*time.Second)
	defer cancel()
	reply := serviceReply{Report: serviceResult{Tool: linkTool, At: stamp(), Action: op.Name, Port: port, Stage: "Open KKL"}}
	r := &reply.Report
	s, err := openPort(port)
	if err == nil {
		defer s.Close()
		if run && op.Kind == "actuators" {
			d.outputMu.Lock()
			d.finishOutput = cancel
			d.outputMu.Unlock()
			defer func() { d.outputMu.Lock(); d.finishOutput = nil; d.outputMu.Unlock() }()
		}
		err = r.perform(ctx, s, op, a, time.Sleep, wait)
	}
	if err != nil {
		r.Error = err.Error()
	} else if !run {
		var token [24]byte
		if _, e := rand.Read(token[:]); e != nil {
			http.Error(w, "Cannot issue confirmation", 500)
			return
		}
		reply.Ticket = fmt.Sprintf("%x", token)
		d.ticket = &approval{reply.Ticket, port, op, time.Now().Add(90 * time.Second), bytes.Clone(r.ID.idRecord), r.Before}
	}
	json.NewEncoder(w).Encode(reply)
}
