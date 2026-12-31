// 59F Lab K-Line listener. This command is separate from the active Lab binary.
package main

import (
	"context"
	"crypto/rand"
	"crypto/subtle"
	_ "embed"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"os/signal"
	"path/filepath"
	"sync"
	"time"
)

//go:embed desk.html
var desk string

type app struct {
	host, key, root string
	list            func() []Device
	open            func(string, uint32) (receiver, error)
	mu              sync.Mutex
	current         *job
	closing         bool
}

func (a *app) halt() {
	if a.current != nil && a.current.snapshot().Running {
		close(a.current.stop)
		<-a.current.done
	}
}
func (a *app) shutdown() {
	a.mu.Lock()
	defer a.mu.Unlock()
	a.closing = true
	a.halt()
}
func (a *app) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("X-Content-Type-Options", "nosniff")
	w.Header().Set("Referrer-Policy", "no-referrer")
	w.Header().Set("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
	if origin := r.Header.Get("Origin"); r.Host != a.host || origin != "" && origin != "http://"+a.host {
		http.Error(w, "Local access only", 403)
		return
	}
	if r.Method == "GET" && r.URL.Path == "/" {
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		io.WriteString(w, desk)
		return
	}
	if r.Method != "POST" || a.key == "" || subtle.ConstantTimeCompare([]byte(r.Header.Get("X-Lab-Key")), []byte(a.key)) != 1 {
		http.Error(w, "Use the complete address in the console.", 403)
		return
	}
	if r.URL.Path == "/review" && r.URL.RawQuery == "" {
		reviewHTTP(w, r)
		return
	}
	if r.URL.RawQuery != "" || r.ContentLength < 0 || r.ContentLength > 512 || (r.ContentLength != 0 && r.URL.Path != "/start") {
		http.Error(w, "Unexpected request", 400)
		return
	}
	a.mu.Lock()
	defer a.mu.Unlock()
	if a.closing {
		http.Error(w, "Listener closed", 409)
		return
	}
	var state status
	if a.current != nil {
		state = a.current.snapshot()
	}
	var result any
	switch r.URL.Path {
	case "/ports":
		result = a.list()
	case "/status":
	case "/start":
		if state.Running {
			http.Error(w, "Already recording", 409)
			return
		}
		var c config
		dec := json.NewDecoder(r.Body)
		dec.DisallowUnknownFields()
		if dec.Decode(&c) != nil || dec.Decode(&struct{}{}) != io.EOF {
			http.Error(w, "Invalid settings", 400)
			return
		}
		found := false
		for _, d := range a.list() {
			if d.Port == c.Port && d.Port != "" {
				found = true
				break
			}
		}
		if !found {
			http.Error(w, "Refresh and select the KKL port", 400)
			return
		}
		j, e := start(a.root, c, a.open)
		if e != nil {
			http.Error(w, e.Error(), 400)
			return
		}
		a.current = j
		fmt.Println("Listening on", c.Port, "at", c.Baud, "baud. Saving to", j.snapshot().Folder)
	case "/mark":
		if !state.Running || state.Marked || state.Bytes == 0 {
			http.Error(w, "No active model check with data", 409)
			return
		}
		select {
		case a.current.mark <- struct{}{}:
		case <-a.current.done:
		}
	case "/stop":
		a.halt()
	default:
		http.NotFound(w, r)
		return
	}
	if result == nil {
		if a.current != nil {
			state = a.current.snapshot()
		}
		result = state
	}
	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(result)
}
func main() {
	exe, err := os.Executable()
	if err != nil {
		log.Fatal(err)
	}
	root := filepath.Join(filepath.Dir(exe), "59F-Lab-logs")
	l, err := net.Listen("tcp4", "127.0.0.1:0")
	if err != nil {
		log.Fatal(err)
	}
	var key [24]byte
	if _, err = rand.Read(key[:]); err != nil {
		log.Fatal(err)
	}
	a := &app{host: l.Addr().String(), root: root, key: fmt.Sprintf("%x", key), list: devices, open: openRX}
	url := "http://" + a.host + "/#" + a.key
	srv := &http.Server{Handler: a, ReadHeaderTimeout: 4 * time.Second, ReadTimeout: 6 * time.Second, WriteTimeout: 12 * time.Second, IdleTimeout: 60 * time.Second, MaxHeaderBytes: 8192}
	ctx, release := signal.NotifyContext(context.Background(), os.Interrupt)
	defer release()
	done := make(chan error, 1)
	go func() { done <- srv.Serve(l) }()
	fmt.Println("59F Lab  |  K-Line listener 1.1  |  Receive only\n\n"+url+"\n\nUse a physically RX-only tap. Keep this window open.\nStop and save in the browser or press Ctrl+C here to quit.\nCapture folder:", root)
	openBrowser(url)
	select {
	case err = <-done:
		if !errors.Is(err, http.ErrServerClosed) {
			log.Println(err)
		}
	case <-ctx.Done():
		srv.Close()
	}
	a.shutdown()
}
