package main

import (
	"crypto/sha256"
	"encoding/json"
	"errors"
	"fmt"
	"hash"
	"io"
	"os"
	"path/filepath"
	"sync"
	"time"
)

// No write, break, initialization, control-line or diagnostic operation.
type receiver interface {
	Receive([]byte) (int, uint32, error)
	Close() error
}
type Device struct{ Port, Name, USB string }
type config struct {
	Port     string
	Baud     uint32
	Isolated bool
}
type status struct {
	evidence
	Port                             string
	Baud                             uint32
	Running                          bool
	Folder, StartedUTC               string
	ElapsedUS, LastUS, Bytes, Chunks int64
	Marked                           bool
	MarkUS, MarkOffset               int64
	Flags                            uint32
	Warnings                         int
	Error, SHA256                    string
	FileVerified                     bool
}
type event struct {
	Kind   string `json:"kind"`
	US     int64  `json:"us"`
	Offset int64  `json:"offset"`
	Length int    `json:"length,omitempty"`
	Flags  uint32 `json:"flags,omitempty"`
}
type job struct {
	mu               sync.Mutex
	view             status
	stop, mark, done chan struct{}
}

func (j *job) snapshot() status { j.mu.Lock(); defer j.mu.Unlock(); return j.view }
func (j *job) publish(s status) { j.mu.Lock(); j.view = s; j.mu.Unlock() }

type files struct {
	raw, index *os.File
	enc        *json.Encoder
	hash       hash.Hash
}

func create(path string) (*os.File, error) {
	return os.OpenFile(path, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
}
func openFiles(root string, s *status) (*files, error) {
	if e := os.MkdirAll(root, 0700); e != nil {
		return nil, e
	}
	folder, e := os.MkdirTemp(root, "59F-KLine-"+time.Now().UTC().Format("20060102-150405")+"-")
	if e != nil {
		return nil, e
	}
	s.Folder = folder
	raw, e := create(filepath.Join(folder, "stream.raw"))
	if e != nil {
		return nil, e
	}
	index, e := create(filepath.Join(folder, "timeline.jsonl"))
	if e != nil {
		raw.Close()
		return nil, e
	}
	return &files{raw, index, json.NewEncoder(index), sha256.New()}, nil
}
func (f *files) sync() error  { return errors.Join(f.raw.Sync(), f.index.Sync()) }
func (f *files) close() error { return errors.Join(f.sync(), f.raw.Close(), f.index.Close()) }
func (f *files) append(s *status, elapsed time.Duration, buf []byte, flags uint32) error {
	evt := event{"rx", elapsed.Microseconds(), s.Bytes, len(buf), flags}
	if len(buf) > 0 {
		n, e := f.raw.Write(buf)
		f.hash.Write(buf[:n])
		s.Bytes += int64(n)
		s.Chunks++
		s.LastUS = evt.US
		if e != nil {
			return e
		}
		if n != len(buf) {
			return io.ErrShortWrite
		}
	}
	if flags != 0 {
		s.Flags |= flags
		s.Warnings++
	}
	return f.enc.Encode(evt)
}
func summary(s status) error {
	out, err := create(filepath.Join(s.Folder, "summary.json"))
	if err != nil {
		return err
	}
	enc := json.NewEncoder(out)
	enc.SetIndent("", "  ")
	return errors.Join(enc.Encode(s), out.Sync(), out.Close())
}
func start(root string, c config, open func(string, uint32) (receiver, error)) (*job, error) {
	if !c.Isolated {
		return nil, errors.New("Confirm the hardware RX-only connection first")
	}
	switch c.Baud {
	case 9600, 10400, 19200, 38400, 57600, 62000, 115200:
	default:
		return nil, errors.New("Choose a supported baud rate")
	}
	s := status{Port: c.Port, Baud: c.Baud, Running: true}
	f, e := openFiles(root, &s)
	if e != nil {
		return nil, fmt.Errorf("Use an extracted, writable local folder. %w", e)
	}
	rx, e := open(c.Port, c.Baud)
	if e != nil {
		f.close()
		return nil, e
	}
	begin := time.Now()
	s.StartedUTC = begin.UTC().Format(time.RFC3339Nano)
	if e = f.enc.Encode(map[string]any{"kind": "start", "utc": s.StartedUTC, "port": s.Port, "baud": s.Baud, "format": "8N1", "version": "1.0"}); e != nil {
		rx.Close()
		f.close()
		return nil, e
	}
	j := &job{view: s, stop: make(chan struct{}), mark: make(chan struct{}), done: make(chan struct{})}
	go j.run(rx, f, s, begin)
	return j, nil
}

// Compare the closed file to the streaming digest. This only tests local storage.
func verifyRaw(s status) error {
	in, e := os.Open(filepath.Join(s.Folder, "stream.raw"))
	if e != nil {
		return e
	}
	h := sha256.New()
	n, e := io.Copy(h, in)
	if e = errors.Join(e, in.Close()); e != nil {
		return e
	}
	if n != s.Bytes || fmt.Sprintf("%x", h.Sum(nil)) != s.SHA256 {
		return errors.New("Raw file size or SHA-256 mismatch")
	}
	return nil
}

func (j *job) run(rx receiver, f *files, s status, begin time.Time) {
	defer close(j.done)
	err := j.record(rx, f, &s, begin)
	err = errors.Join(err, rx.Close())
	s.ElapsedUS = time.Since(begin).Microseconds()
	err = errors.Join(err, f.enc.Encode(event{Kind: "end", US: s.ElapsedUS, Offset: s.Bytes}), f.close())
	s.Running = false
	s.SHA256 = fmt.Sprintf("%x", f.hash.Sum(nil))
	checkErr := verifyRaw(s)
	s.FileVerified = checkErr == nil
	err = errors.Join(err, checkErr)
	if err != nil {
		s.Error = err.Error()
	}
	if e := summary(s); e != nil {
		s.Error = errors.Join(err, e).Error()
	}
	j.publish(s)
	fmt.Printf("\nStopped after %d bytes in %s\n", s.Bytes, s.Folder)
	if s.Error != "" {
		fmt.Println("Incomplete capture:", s.Error)
	}
}

func (j *job) record(rx receiver, f *files, s *status, begin time.Time) error {
	var model recognizer
	var buf [4096]byte
	lastSync := time.Duration(0)
	for {
		select {
		case <-j.stop:
			return nil
		case <-j.mark:
			if !s.Marked {
				s.MarkUS = time.Since(begin).Microseconds()
				s.MarkOffset = s.Bytes
				s.Marked = true
				if e := f.enc.Encode(event{Kind: "read_marker", US: s.MarkUS, Offset: s.MarkOffset}); e != nil {
					return e
				}
				j.publish(*s)
			}
		default:
		}
		n, flags, e := rx.Receive(buf[:])
		elapsed := time.Since(begin)
		s.ElapsedUS = elapsed.Microseconds()
		if n > 0 || flags != 0 {
			if err := f.append(s, elapsed, buf[:n], flags); err != nil {
				return err
			}
			if !s.Marked && n > 0 {
				model.accept(elapsed, buf[:n])
				s.evidence = model.evidence
			}
		}
		if e != nil {
			return e
		}
		if elapsed-lastSync >= time.Second {
			if err := f.sync(); err != nil {
				return err
			}
			lastSync = elapsed
		}
		j.publish(*s)
	}
}
