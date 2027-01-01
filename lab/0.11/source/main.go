package main

import (
	"context"
	"crypto/rand"
	"crypto/subtle"
	_ "embed"
	"encoding/json"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"os/signal"
	"path/filepath"
	"strings"
	"sync"
	"time"
)

//go:embed capture.js
var captureJS string

//go:embed desk.html
var template string

//go:embed diagnostics.js
var diagnostics string

//go:embed decoder.js
var decoderJS string

//go:embed flash.js
var flashJS string

//go:embed session.js
var sessionJS string

//go:embed connection.js
var connectionJS string

//go:embed service.js
var serviceJS string

var page = func() string {
	catalog, err := json.Marshal(channels())
	if err != nil {
		panic(err)
	}
	ops, err := json.Marshal(operations)
	if err != nil {
		panic(err)
	}
	ui := strings.Replace(serviceJS, "/*CHANNELS*/", string(catalog), 1)
	ui = strings.Replace(ui, "/*OPERATIONS*/", string(ops), 1)
	var presets [][2]string
	for _, g := range records {
		presets = append(presets, [2]string{g.ID + " · " + g.Name, hexLine(g.Members)})
	}
	groupJSON, err := json.Marshal(presets)
	if err != nil {
		panic(err)
	}
	ui = strings.Replace(ui, "/*PRESETS*/", string(groupJSON), 1)

	labels, err := json.Marshal(descriptions)
	if err != nil {
		panic(err)
	}
	js := strings.Replace(diagnostics, "/*DTC_NAMES*/", string(labels), 1)
	html := strings.Replace(template, "/* DIAGNOSTICS */", js, 1)
	html = strings.Replace(html, "/* SERVICE */", ui, 1)
	html = strings.Replace(html, "/* CAPTURE */", captureJS, 1)
	html = strings.Replace(html, "/* SESSION */", sessionJS, 1)
	html = strings.Replace(html, "/* CONNECTION */", connectionJS, 1)
	html = strings.Replace(html, "/* DECODER */", decoderJS, 1)
	return strings.Replace(html, "/* FLASH */", flashJS, 1)
}()

type desk struct {
	capMu        sync.Mutex
	outputMu     sync.Mutex
	finishOutput context.CancelFunc
	capture      *captureJob
	addr, key    string
	lock         sync.Mutex
	ticket       *approval
	checked      *flashCheck // One use. Read and updated only while holding lock.
}

func (d *desk) ServeHTTP(w http.ResponseWriter, q *http.Request) {
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("Referrer-Policy", "no-referrer")
	w.Header().Set("X-Content-Type-Options", "nosniff")
	w.Header().Set("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
	if q.Host != d.addr {
		http.Error(w, "Local access only", 403)
		return
	}
	origin := q.Header.Get("Origin")
	if origin != "" && origin != "http://"+d.addr {
		http.Error(w, "Local access only", 403)
		return
	}
	if q.Method == "GET" && q.URL.Path == "/" {
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		fmt.Fprint(w, page)
		return
	}
	if q.Method != "POST" || subtle.ConstantTimeCompare([]byte(q.Header.Get("X-Lab-Key")), []byte(d.key)) != 1 || d.key == "" {
		http.Error(w, "Open the address printed by the program", 403)
		return
	}
	w.Header().Set("Content-Type", "application/json")
	switch q.URL.Path {
	case "/capture", "/capture-status", "/capture-stop":
		d.captureHTTP(w, q)
	case "/finish-output":
		d.outputMu.Lock()
		if d.finishOutput == nil {
			d.outputMu.Unlock()
			http.Error(w, "No active test", 409)
			return
		}
		d.finishOutput()
		d.outputMu.Unlock()
		w.WriteHeader(http.StatusNoContent)
	case "/prepare-service", "/run-service":
		d.serviceHTTP(w, q)
	case "/ports":
		json.NewEncoder(w).Encode(devices())
	case "/cable-echo":
		mode := q.Header.Get("X-Echo-Mode")
		if len(q.Header.Values("X-Echo-Mode")) != 1 || echoRates(mode) == nil {
			http.Error(w, "Select a fixed cable test", 400)
			return
		}
		if q.Header.Get("X-Cable-Only") != "powered-no-ecu" || q.Header.Get("X-USB-Only") != "" ||
			q.Header.Get("X-Bench-Verified") != "" || q.ContentLength != 0 ||
			len(q.TransferEncoding) != 0 || q.URL.RawQuery != "" {
			http.Error(w, "Isolate the KKL from the ECU and vehicle before testing", 400)
			return
		}
		if !d.lock.TryLock() {
			http.Error(w, "A request is in progress", 409)
			return
		}
		defer d.lock.Unlock()
		d.checked = nil
		d.ticket = nil
		json.NewEncoder(w).Encode(checkCable(q.Context(), q.Header.Get("X-Port"), mode, devices(), openEcho))
	case "/driver-rates":
		if q.Header.Get("X-USB-Only") != "disconnected" || q.Header.Get("X-Bench-Verified") != "" || q.ContentLength != 0 ||
			len(q.TransferEncoding) != 0 || q.URL.RawQuery != "" {
			http.Error(w, "Disconnect the vehicle and ECU first", 400)
			return
		}
		if !d.lock.TryLock() {
			http.Error(w, "A request is in progress", 409)
			return
		}
		defer d.lock.Unlock()
		d.checked = nil
		d.ticket = nil
		json.NewEncoder(w).Encode(checkDriver(q.Header.Get("X-Port"), devices(), openSettings))
	case "/decoder-receive":
		if q.Header.Get("X-Port") != "" || q.URL.RawQuery != "" {
			http.Error(w, "Decoder replay is offline only", 400)
			return
		}
		data, err := io.ReadAll(http.MaxBytesReader(w, q.Body, 2*rxStream))
		if err != nil {
			http.Error(w, "Invalid or oversized receiver input", 400)
			return
		}
		out, err := reviewDecoder(q.Header.Get("X-Lab-Input"), data)
		if err != nil {
			http.Error(w, err.Error(), 400)
			return
		}
		json.NewEncoder(w).Encode(out)
	case "/review-header":
		v, err := reviewHeader(http.MaxBytesReader(w, q.Body, 64<<10))
		if err != nil {
			http.Error(w, err.Error(), http.StatusBadRequest)
			return
		}
		json.NewEncoder(w).Encode(v)
	case "/review-id":
		v, err := reviewID(http.MaxBytesReader(w, q.Body, 16<<10))
		if err != nil {
			http.Error(w, err.Error(), 400)
			return
		}
		json.NewEncoder(w).Encode(v)
	case "/identify", "/faults", "/live", "/flash", "/connection", "/session-log":
		if !d.lock.TryLock() {
			http.Error(w, "A request is in progress", 409)
			return
		}
		defer d.lock.Unlock()
		checked := d.checked
		d.checked = nil
		d.ticket = nil
		name := q.Header.Get("X-Port")
		if !validPort.MatchString(name) {
			http.Error(w, "Choose a local USB serial port", 400)
			return
		}
		if q.URL.Path == "/session-log" && (len(q.Header.Values("X-Session-Plan")) != 1 ||
			!validPlan(q.Header.Get("X-Session-Plan")) || len(q.Header.Values("X-Port")) != 1 ||
			len(q.Header.Values("X-Bench-Verified")) != 1 || q.Header.Get("X-Bench-Verified") != "yes" ||
			q.Header.Get("X-USB-Only") != "" || q.Header.Get("X-Cable-Only") != "" || q.ContentLength != 0 ||
			len(q.TransferEncoding) != 0 || q.URL.RawQuery != "") {
			http.Error(w, "Confirm the spare and select a fixed session test", 400)
			return
		}
		list := devices()
		if q.URL.Path == "/connection" {
			if q.Header.Get("X-Bench-Verified") != "yes" || q.ContentLength != 0 ||
				len(q.TransferEncoding) != 0 || q.URL.RawQuery != "" {
				http.Error(w, "Confirm the isolated bench and select a port", http.StatusBadRequest)
				return
			}
			report := newLink(list)
			report.run(name, devices(), openPort, time.Sleep)
			json.NewEncoder(w).Encode(report)
			return
		}
		for _, port := range list {
			if port.Port == name {
				switch q.URL.Path {
				case "/session-log":
					if port.USB != "0403:6001" {
						http.Error(w, "Select the FTDI KKL port", 400)
						return
					}
					streamSession(w, q, name)
				case "/flash":
					d.checked = streamFlash(w, q, name, checked)
				case "/live":
					streamLive(w, q, name)
				case "/faults":
					json.NewEncoder(w).Encode(scan(name))
				default:
					json.NewEncoder(w).Encode(run(name))
				}
				return
			}
		}
		http.Error(w, "Port unavailable. Refresh the list.", 400)
	default:
		http.NotFound(w, q)
	}
}
func streamLive(w http.ResponseWriter, q *http.Request, name string) {
	p, err := chooseLive(q)
	if err != nil {
		http.Error(w, err.Error(), 400)
		return
	}
	// The request deadline bounds the run even if a browser disappears.
	ctx, cancel := context.WithTimeout(q.Context(), 600*time.Second)
	defer cancel()
	rc := http.NewResponseController(w)
	if err := rc.SetWriteDeadline(time.Now().Add(605 * time.Second)); err != nil {
		http.Error(w, "This server cannot stream a bounded run", 500)
		return
	}
	w.Header().Set("Content-Type", "application/x-ndjson")
	enc := json.NewEncoder(w)
	emit := func(v event) error {
		if err := enc.Encode(v); err != nil {
			return err
		}
		return rc.Flush()
	}
	s, err := openPort(name)
	if err == nil {
		defer s.Close()
		if p.fiat {
			err = pollFiat(ctx, s, p, emit, time.Sleep)
		} else {
			err = pollOBD(ctx, s, p.rounds, p.obd, emit, time.Sleep, p.fast)
		}
	}
	final := event{Kind: "done", Time: time.Now().UTC().Format(time.RFC3339Nano)}
	if err != nil {
		final.Kind = "error"
		final.Message = err.Error()
	}
	emit(final)
}

func main() {
	if len(os.Args) > 1 {
		var obj any
		switch strings.ToLower(os.Args[1]) {
		case "check":
			exe, err := os.Executable()
			if err != nil || !filepath.IsAbs(exe) || len(os.Args) != 2 {
				fmt.Println("Run the program with just the check argument from an extracted folder.")
				os.Exit(3)
			}
			os.Exit(checkConsole(os.Stdin, os.Stdout, filepath.Dir(exe), adapter{devices, openPort, time.Sleep}))
		case "ports":
			obj = devices()
		default:
			fmt.Println("Use ports to list devices, check to test the connection, or no arguments for the desktop tool.")
			os.Exit(1)
		}
		enc := json.NewEncoder(os.Stdout)
		enc.SetIndent("", "  ")
		enc.Encode(obj)
		return
	}
	l, e := net.Listen("tcp4", "127.0.0.1:0")
	if e != nil {
		log.Fatal(e)
	}
	var buf [24]byte
	if _, e = rand.Read(buf[:]); e != nil {
		log.Fatal(e)
	}
	d := &desk{addr: l.Addr().String(), key: fmt.Sprintf("%x", buf)}
	url := "http://" + d.addr + "/#" + d.key
	fmt.Println("59F Lab   |   HW303   |   v0.11\n\nOpen this local address in your browser\n\n" + url + "\n\nKeep this window open. Press Ctrl+C here to quit.\nUse one isolated bench ECU. Diagnostic actions can erase learned data or energize outputs.\nThe 1808-0MZ refused the flash service. Review saved reports offline.")
	openBrowser(url)
	srv := &http.Server{Handler: d, ReadHeaderTimeout: 4 * time.Second, ReadTimeout: 6 * time.Second, WriteTimeout: 12 * time.Second, IdleTimeout: 60 * time.Second, MaxHeaderBytes: 8192}
	interrupt, release := signal.NotifyContext(context.Background(), os.Interrupt)
	defer release()
	done := make(chan error, 1)
	go func() { done <- srv.Serve(l) }()
	select {
	case err := <-done:
		log.Println(err)
	case <-interrupt.Done():
		release()
		srv.Close()
	}
	// Ctrl+C normally gives the recorder a chance to drain and sync its CSV.
	d.capMu.Lock()
	if d.capture != nil && d.capture.status().Running {
		d.capture.cancel()
		d.lock.Lock()
		d.lock.Unlock()
	}
	d.capMu.Unlock()
	// Let a cancelled handler attempt output release before process exit.
	d.lock.Lock()
	d.lock.Unlock()
}
