package main

import (
	"context"
	"encoding/csv"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
	"sync"
	"time"
)

type canView struct {
	ID, Format, Data, Kind, Hint string
	DLC                          int
	Count, DeviceUS, PeriodUS    uint64
	AtMS                         int64
}
type obdView struct {
	PID, Name, Reading, Unit, Detail string
	AtMS                             int64
}
type captureView struct {
	Running                                                           bool
	File, State, Error, CANPort, KKLPort, Set, OBD, Mode              string
	Minutes, Rate                                                     int
	ElapsedMS                                                         int64
	Frames, Attempts, Samples, Invalid, Gaps, Missed, Overrun, Issues uint64
	More                                                              bool
	IDs                                                               []canView
	Readings                                                          []obdView
}
type captureJob struct {
	mu     sync.Mutex
	view   captureView
	cancel context.CancelFunc
}

func (j *captureJob) publish(v captureView) {
	j.mu.Lock()
	defer j.mu.Unlock()
	j.view = v // immutable snapshots, no shared maps
}
func (j *captureJob) status() captureView {
	j.mu.Lock()
	defer j.mu.Unlock()
	return j.view
}

func capturePorts(list []Device, can, kkl string) bool {
	if !validPort.MatchString(can) || kkl == can || (kkl != "" && !validPort.MatchString(kkl)) {
		return false
	}
	a, b := false, kkl == ""
	for _, d := range list {
		if d.Port == can {
			if d.USB == "0403:6001" {
				return false
			}
			a = true
		}
		if kkl != "" && d.Port == kkl {
			b = d.USB == "0403:6001"
		}
	}
	return a && b
}

func (d *desk) captureHTTP(w http.ResponseWriter, q *http.Request) {
	if q.ContentLength != 0 || len(q.TransferEncoding) != 0 || q.URL.RawQuery != "" {
		http.Error(w, "No capture body or query accepted", 400)
		return
	}
	d.capMu.Lock()
	defer d.capMu.Unlock()
	if q.URL.Path == "/capture" {
		get := q.Header.Get
		v := captureView{CANPort: get("X-Can-Port"), KKLPort: get("X-Port"), Set: get("X-Obd-Set"), Running: true, State: "Waiting for the S3 heartbeat", OBD: "Off"}
		v.Minutes = map[string]int{"1": 1, "5": 5, "15": 15, "30": 30, "60": 60}[get("X-Duration")]
		if v.Minutes == 0 || get("X-Capture-Verified") != "yes" || (v.Set != "focus" && v.Set != "all" && v.Set != "rapid" && v.Set != "rpm") || !capturePorts(devices(), v.CANPort, v.KKLPort) {
			http.Error(w, "Verify the receiver and select distinct USB ports. KKL requires FTDI 0403:6001.", 400)
			return
		}
		if !d.lock.TryLock() {
			http.Error(w, "A request is in progress", 409)
			return
		}
		d.checked = nil
		d.ticket = nil
		if v.KKLPort != "" {
			v.OBD = "Waiting for logger"
		}
		ctx, cancel := context.WithTimeout(context.Background(), time.Duration(v.Minutes)*time.Minute)
		j := &captureJob{view: v, cancel: cancel}
		d.capture = j
		go func() {
			defer d.lock.Unlock()
			defer cancel()
			runCapture(ctx, j, v)
		}()
	}
	if d.capture == nil {
		json.NewEncoder(w).Encode(captureView{State: "Ready", OBD: "Off"})
		return
	}
	if q.URL.Path == "/capture-stop" {
		d.capture.cancel()
	}
	json.NewEncoder(w).Encode(d.capture.status())
}

type stamped struct {
	at time.Time
	e  event
}

func obdWorker(ctx context.Context, port, group string, out chan<- stamped) {
	defer close(out)
	emit := func(e event) error {
		select {
		case out <- stamped{time.Now(), e}:
			return nil
		case <-ctx.Done():
			return ctx.Err()
		}
	}
	s, err := openPort(port)
	if err == nil {
		defer s.Close()
		var selected []parameter
		for _, p := range signals {
			if group == "all" || p.pid == 12 || (group != "rpm" && (p.pid == 5 || p.pid == 13)) {
				selected = append(selected, p)
			}
		}
		err = pollOBD(ctx, s, 0, selected, emit, time.Sleep, group == "rapid" || group == "rpm")
	}
	if err != nil && ctx.Err() == nil {
		emit(event{Kind: "error", Message: err.Error()})
	}
}

func runCapture(ctx context.Context, j *captureJob, v captureView) {
	began := time.Now()
	ids := map[string]canView{}
	readings := map[string]obdView{}
	snapshot := func() {
		v.ElapsedMS = time.Since(began).Milliseconds()
		v.IDs = nil
		v.Readings = nil
		for _, r := range ids {
			v.IDs = append(v.IDs, r)
		}
		for _, r := range readings {
			v.Readings = append(v.Readings, r)
		}
		sort.Slice(v.IDs, func(i, k int) bool { a, b := v.IDs[i], v.IDs[k]; return a.Format+a.ID < b.Format+b.ID })
		sort.Slice(v.Readings, func(i, k int) bool { return v.Readings[i].PID < v.Readings[k].PID })
		j.publish(v)
	}
	err := record(ctx, began, &v, ids, readings, snapshot)
	v.Running = false
	if err != nil {
		v.Error = err.Error()
		v.State = "Interrupted"
	} else if ctx.Err() == context.DeadlineExceeded {
		v.State = "Time limit reached"
	} else {
		v.State = "Stopped"
	}
	if v.KKLPort != "" && !strings.HasPrefix(v.OBD, "Stopped") {
		v.OBD = "Closed"
	}
	snapshot()
}

// All disk I/O belongs to one goroutine. OBD sampling has a separate worker
// with its own serial handle. No send, break or clear on the logger port.
func record(parent context.Context, start time.Time, v *captureView, ids map[string]canView, readings map[string]obdView, snapshot func()) (result error) {
	rx, err := openLogger(v.CANPort)
	if err != nil {
		return fmt.Errorf("Logger port: %w", err)
	}
	defer rx.Close()
	home, err := os.UserHomeDir()
	if err != nil {
		return err
	}
	dir := filepath.Join(home, "59F-Lab-logs")
	if err = os.MkdirAll(dir, 0700); err != nil {
		return err
	}
	f, err := os.CreateTemp(dir, "59F-CAN-"+start.UTC().Format("20060102-150405")+"-*.csv")
	if err != nil {
		return err
	}
	v.File = f.Name()
	w := csv.NewWriter(f)
	// elapsed_us is monotonic PC arrival time. Independent sources can be
	// delivered in adjacent batches out of order. esp_us is a separate clock.
	header := strings.Split("elapsed_us,utc,source,kind,esp_us,seq,can_id_hex,format,dlc,data_hex,pid_hex,name,value,unit,detail,trace,seq_gap,missed,overrun,issues", ",")
	if err = w.Write(header); err != nil {
		f.Close()
		return err
	}
	row := func(at time.Time, src, kind string) []string {
		r := make([]string, len(header))
		r[0] = strconv.FormatInt(at.Sub(start).Microseconds(), 10)
		r[1] = at.UTC().Format(time.RFC3339Nano)
		r[2] = src
		r[3] = kind
		return r
	}
	note := func(kind, msg string) error {
		r := row(time.Now(), "LAB", kind)
		r[14] = msg
		return w.Write(r)
	}
	defer func() {
		action := "stop"
		detail := "Operator stop"
		if result != nil {
			action = "interrupted"
			detail = result.Error()
		} else if parent.Err() == context.DeadlineExceeded {
			detail = "Time limit"
		}
		nerr := note(action, fmt.Sprintf("%s | records %d | invalid lines %d | gaps %d", detail, v.Frames, v.Invalid, v.Gaps))
		w.Flush()
		result = errors.Join(result, nerr, w.Error(), f.Sync(), f.Close())
	}()
	if err = note("start", fmt.Sprintf("%s | S3 %s | KKL %s | %s", linkTool, v.CANPort, v.KKLPort, v.Set)); err != nil {
		return err
	}
	ctx, cancel := context.WithCancel(parent)
	var events chan stamped
	process := func(s stamped) error {
		e := s.e
		r := row(s.at, "OBD", e.Kind)
		r[10] = e.PID
		r[11] = e.Name
		r[13] = e.Unit
		r[14] = e.Message
		r[15] = strings.Join(e.Trace, " | ")
		if e.Value != nil {
			r[12] = strconv.FormatFloat(*e.Value, 'f', -1, 64)
			v.Samples++
		}
		switch e.Kind {
		case "sample", "unavailable":
			v.OBD = "Polling Mode 01"
			readings[e.PID] = obdView{e.PID, e.Name, r[12], e.Unit, e.Message, s.at.Sub(start).Milliseconds()}
		case "error":
			v.OBD = "Stopped · " + e.Message
		}
		return w.Write(r)
	}
	defer func() {
		cancel()
		if events != nil {
			for s := range events {
				if e := process(s); e != nil && result == nil {
					result = e
				}
			}
		}
	}()
	var stream streamState
	var lines lineBuffer
	var buf [4096]byte
	last := time.Now()
	flush := last
	snapshot()
	for ctx.Err() == nil {
		n, e := rx.Receive(buf[:])
		if e != nil {
			return fmt.Errorf("Logger disconnected: %w", e)
		}
		now := time.Now()
		if n > 0 {
			err = lines.feed(buf[:n], func(p packet, valid bool) error {
				first := stream.first.boot == ""
				if !valid {
					if !first {
						v.Invalid++
					}
					return nil
				}
				if first && p.kind != "S" {
					return nil
				}
				gap, e := stream.track(p)
				if e != nil {
					return e
				}
				v.Gaps += gap
				r := row(now, "CAN", map[string]string{"S": "heartbeat", "A": "no_ack", "K": "ack", "F": "twai"}[p.kind])
				r[4] = fmt.Sprint(p.us)
				r[5] = fmt.Sprint(p.seq)
				r[16] = fmt.Sprint(gap)
				if p.kind == "S" {
					last = now
					v.Mode = p.mode
					v.Rate = p.rate
					v.State = "Recording"
					v.Missed = p.missed - stream.first.missed
					v.Overrun = p.overrun - stream.first.overrun
					v.Issues = p.issues - stream.first.issues
					r[2] = "S3"
					r[14] = fmt.Sprintf("%s %s %d kbit/s", p.boot, p.mode, p.rate)
					r[17] = fmt.Sprint(p.missed)
					r[18] = fmt.Sprint(p.overrun)
					r[19] = fmt.Sprint(p.issues)
					if first && v.KKLPort != "" && ctx.Err() == nil {
						v.OBD = "Connecting"
						events = make(chan stamped, 16)
						go obdWorker(ctx, v.KKLPort, v.Set, events)
					}
				} else {
					r[6] = "0x" + p.id
					r[7] = p.format
					r[8] = fmt.Sprint(p.dlc)
					r[9] = p.data
					v.Frames++
					if p.kind == "A" {
						v.Attempts++
					}
					key := p.format + p.id
					prev, ok := ids[key]
					if ok || len(ids) < 256 {
						cv := canView{ID: r[6], Format: p.format, Data: p.data, Kind: r[3], DLC: p.dlc, Hint: candidate(p), Count: prev.Count + 1, DeviceUS: p.us, AtMS: now.Sub(start).Milliseconds()}
						if ok {
							cv.PeriodUS = p.us - prev.DeviceUS
						}
						ids[key] = cv
					} else {
						v.More = true
					}
				}
				return w.Write(r)
			})
			if err != nil {
				return err
			}
		}
		select {
		case s, open := <-events:
			if !open {
				events = nil
			} else if err = process(s); err != nil {
				return err
			}
		default:
		}
		if stream.first.boot == "" {
			if now.Sub(last) > 7*time.Second {
				return errors.New("No 59F logger heartbeat. Check USB port, sketch and 921600 baud. KKL stayed closed")
			}
		} else if now.Sub(last) > 3*time.Second {
			return errors.New("Lost S3 heartbeat for 3 seconds")
		}
		if now.Sub(flush) >= 350*time.Millisecond {
			w.Flush()
			if err = w.Error(); err != nil {
				return err
			}
			info, e := f.Stat()
			if e != nil {
				return e
			}
			if info.Size() >= 1<<30 {
				return errors.New("Reached the 1 GiB capture limit")
			}
			flush = now
			snapshot()
		}
		if n == 0 {
			time.Sleep(time.Millisecond)
		}
	}
	return nil
}
