package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

// Offline fixtures only. Identity fields are public, padding and date synthetic.
func unhex(s string) []byte {
	b, e := hex.DecodeString(strings.ReplaceAll(s, " ", ""))
	if e != nil {
		panic(e)
	}
	return b
}

var query = unhex("82 10 F1 21 80 24")

func checked(b []byte) []byte {
	var sum byte
	for _, v := range b {
		sum += v
	}
	return append(b, sum)
}
func reply() []byte {
	data := make([]byte, 61)
	copy(data, "55181132   IAW59FHW303")
	copy(data[23:], "18080MZ    ")
	copy(data[36:], "59FM3 ")
	copy(data[42:], unhex("0D 07 8F 19 91"))
	return checked(append(unhex("BF F1 10 61 80"), data...))
}
func TestEvidence(t *testing.T) {
	wire := bytes.Join([][]byte{unhex("00 00 81 10 F1 81 03 83 F1 10 C1 EF 8F C3"), query, reply()}, nil)
	for size := 1; size <= len(wire); size++ {
		var r recognizer
		for i := 0; i < len(wire); i += size {
			r.accept(time.Duration(i)*time.Millisecond, wire[i:min(i+size, len(wire))])
		}
		if r.Frames != 4 || !r.Confirmed || r.Requests != 1 {
			t.Fatal(size, r)
		}
	}
	alt := checked(append(unhex("80 F1 10 3F"), reply()[3:66]...))
	var r recognizer
	r.accept(0, checked(unhex("80 10 F1 02 21 80")))
	r.accept(200*time.Millisecond, alt)
	if !r.Confirmed {
		t.Fatal(r)
	}
	for i := range wire {
		if i < 14 {
			continue
		}
		corrupt := bytes.Clone(wire)
		corrupt[i] ^= 1
		var bad recognizer
		bad.accept(0, corrupt)
		if bad.Confirmed {
			t.Fatal("corrupt frame", i)
		}
	}
}
func TestUnsupported(t *testing.T) {
	other := reply()
	other[5] = '6'
	other = checked(other[:66])
	for _, b := range [][]byte{nil, {0}, query, reply(), unhex("21 80"), append(bytes.Clone(query), other...), append(bytes.Clone(query), query...), append(bytes.Clone(query), reply()[:66]...), checked(append(unhex("80 10 F1 49"), append(bytes.Clone(query), reply()...)...))} {
		var r recognizer
		r.accept(0, b)
		if r.Confirmed {
			t.Fatal(r)
		}
	}
	var late recognizer
	late.accept(0, query)
	late.accept(4*time.Second, reply())
	if late.Confirmed || late.Requests != 1 {
		t.Fatal(late)
	}
	var generic recognizer
	generic.accept(0, checked(unhex("82 10 F1 1A 80")))
	generic.accept(0, checked(unhex("83 F1 10 5A 80 01")))
	if generic.Request != "1A 80" || generic.Reply == "" || generic.Confirmed {
		t.Fatal(generic)
	}
	var denied recognizer
	denied.accept(0, query)
	denied.accept(0, checked(unhex("83 F1 10 7F 21 11")))
	denied.accept(0, reply())
	if !strings.Contains(denied.Reply, "Negative") || denied.Confirmed {
		t.Fatal(denied)
	}
}

// Optionally recheck a user's RX records without copying any private log into the release.
func TestPrivateID(t *testing.T) {
	paths := os.Getenv("KLINE_TEST_ID_FILES")
	if paths == "" {
		t.Skip("No private ID files requested")
	}
	for _, path := range filepath.SplitList(paths) {
		b, e := os.ReadFile(path)
		if e != nil {
			t.Fatal(e)
		}
		var v struct{ Trace []string }
		if e = json.Unmarshal(b, &v); e != nil {
			t.Fatal(e)
		}
		var r recognizer
		for _, s := range v.Trace {
			if strings.HasPrefix(s, "RX ") {
				r.accept(0, unhex(s[3:]))
			}
		}
		if !r.Confirmed {
			t.Fatal("No match in supplied trace")
		}
	}
	t.Log("Recognized", len(filepath.SplitList(paths)), "private ID traces")
}

func TestTimedStream(t *testing.T) {
	// 45 minutes of simulated timestamps, 1040 bytes/s, all byte values.
	s := status{}
	f, e := openFiles(t.TempDir(), &s)
	if e != nil {
		t.Fatal(e)
	}
	h := sha256.New()
	var buf [104]byte
	for i := 0; i < 27000; i++ {
		for j := range buf {
			buf[j] = byte(i + j)
		}
		h.Write(buf[:])
		if e = f.append(&s, time.Duration(i+1)*100*time.Millisecond, buf[:], 0); e != nil {
			t.Fatal(e)
		}
	}
	if e = f.close(); e != nil {
		t.Fatal(e)
	}
	b, e := os.ReadFile(f.raw.Name())
	if e != nil {
		t.Fatal(e)
	}
	digest := sha256.Sum256(b)
	if len(b) != 2808000 || !bytes.Equal(h.Sum(nil), digest[:]) || !bytes.Equal(h.Sum(nil), f.hash.Sum(nil)) {
		t.Fatal("stream mismatch")
	}
	in, e := os.Open(f.index.Name())
	if e != nil {
		t.Fatal(e)
	}
	defer in.Close()
	d := json.NewDecoder(in)
	for i := int64(0); i < 27000; i++ {
		var x event
		if d.Decode(&x) != nil || x.Offset != i*104 || x.Length != 104 || x.US != (i+1)*100000 {
			t.Fatal(i, x)
		}
	}
	if d.Decode(&event{}) != io.EOF {
		t.Fatal("trailing events")
	}
	if f.append(&s, time.Hour, buf[:], 0) == nil {
		t.Fatal("ignored storage error")
	}
}

type lost struct{}

func (lost) Receive(p []byte) (int, uint32, error) { return copy(p, query), 8, io.ErrUnexpectedEOF }
func (lost) Close() error                          { return nil }
func TestEarlyDisconnect(t *testing.T) {
	j, err := start(t.TempDir(), config{"COM7", 10400, true}, func(string, uint32) (receiver, error) { return lost{}, nil })
	if err != nil {
		t.Fatal(err)
	}
	<-j.done
	s := j.snapshot()
	if s.Bytes != 6 || s.Error == "" || s.Flags != 8 || s.Warnings != 1 || s.Running {
		t.Fatal(s)
	}
	b, err := os.ReadFile(filepath.Join(s.Folder, "stream.raw"))
	if err != nil || !bytes.Equal(b, query) {
		t.Fatal(err)
	}
	b, err = os.ReadFile(filepath.Join(s.Folder, "summary.json"))
	if err != nil || !bytes.Contains(b, []byte("unexpected EOF")) {
		t.Fatal(err)
	}
}
func TestGuards(t *testing.T) {
	a := &app{host: "127.0.0.1:99", key: "test", root: t.TempDir(), list: func() []Device { return []Device{{Port: "COM7"}} }, open: func(string, uint32) (receiver, error) { t.Fatal("opened"); return nil, nil }}
	for _, test := range []struct {
		path, key, body string
		code            int
	}{
		{"/start", "", "", 403}, {"/send", "test", "", 404}, {"/mark", "test", "", 409}, {"/start", "test", `{"Port":"COM7","Baud":10400}`, 400},
		{"/start", "test", `{"Port":"COM7","Baud":10400,"Isolated":true,"data":"123"}`, 400},
		{"/start", "test", `{"Port":"COM1","Baud":10400,"Isolated":true}`, 400},
		{"/start", "test", `{"Port":"COM7","Baud":0,"Isolated":true}`, 400},
	} {
		r := httptest.NewRequest("POST", "http://"+a.host+test.path, strings.NewReader(test.body))
		r.Header.Set("X-Lab-Key", test.key)
		w := httptest.NewRecorder()
		a.ServeHTTP(w, r)
		if w.Code != test.code {
			t.Fatal(test, w.Code)
		}
	}
}
func TestNoTxAPI(t *testing.T) {
	for _, osName := range []string{"windows", "linux"} {
		src, err := os.ReadFile("serial_" + osName + ".go")
		if err != nil {
			t.Fatal(err)
		}
		for _, bad := range []string{"GENERIC_WRITE", "O_RDWR", "O_WRONLY", "WriteFile", "syscall.Write", "CommBreak", "TIOCSBRK", "TCSBRK", "PurgeComm", "EscapeCommFunction"} {
			if bytes.Contains(src, []byte(bad)) {
				t.Fatal(fmt.Sprintf("%s contains %s", osName, bad))
			}
		}
	}
}

func TestDiskComparison(t *testing.T) {
	s := status{Folder: t.TempDir(), Bytes: 6, SHA256: fmt.Sprintf("%x", sha256.Sum256(query))}
	file := filepath.Join(s.Folder, "stream.raw")
	for _, p := range [][]byte{query, query[:5], bytes.Repeat([]byte{0}, 6)} {
		if err := os.WriteFile(file, p, 0600); err != nil {
			t.Fatal(err)
		}
		if (verifyRaw(s) == nil) != bytes.Equal(p, query) {
			t.Fatal("file comparison", p)
		}
	}
}
