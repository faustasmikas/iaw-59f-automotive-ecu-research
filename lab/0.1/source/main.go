package main

import (
	"crypto/rand"
	"crypto/subtle"
	_ "embed"
	"encoding/json"
	"fmt"
	"log"
	"net"
	"net/http"
	"os"
	"strings"
	"sync"
	"time"
)

//go:embed desk.html
var page string

//go:embed reference.bin
var reference []byte

type desk struct {
	addr, key string
	lock      sync.Mutex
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
	case "/ports":
		json.NewEncoder(w).Encode(devices())
	case "/example":
		json.NewEncoder(w).Encode(demo())
	case "/reference":
		w.Header().Set("Content-Type", "application/octet-stream")
		w.Write(reference)
	case "/identify":
		if !d.lock.TryLock() {
			http.Error(w, "A request is in progress", 409)
			return
		}
		defer d.lock.Unlock()
		name := q.Header.Get("X-Port")
		if !validPort.MatchString(name) {
			http.Error(w, "Choose a local USB serial port", 400)
			return
		}
		for _, port := range devices() {
			if port.Port == name {
				json.NewEncoder(w).Encode(run(name))
				return
			}
		}
		http.Error(w, "Port unavailable. Refresh the list.", 400)
	default:
		http.NotFound(w, q)
	}
}
func main() {
	if len(os.Args) > 1 {
		var obj any
		switch strings.ToLower(os.Args[1]) {
		case "ports":
			obj = devices()
		case "demo":
			obj = demo()
		default:
			fmt.Println("Use demo, ports, or no arguments to start the desktop tool.")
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
	fmt.Println("59F Lab   |   HW303   |   v0.1\n\nOpen this local address in your browser\n\n" + url + "\n\nKeep this window open. Press Ctrl+C here to quit.\nLive mode can request identification only.")
	openBrowser(url)
	srv := &http.Server{Handler: d, ReadHeaderTimeout: 4 * time.Second, ReadTimeout: 6 * time.Second, WriteTimeout: 12 * time.Second, IdleTimeout: 60 * time.Second, MaxHeaderBytes: 8192}
	log.Fatal(srv.Serve(l))
}
