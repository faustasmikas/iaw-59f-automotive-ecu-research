package main

import (
	"archive/zip"
	"bytes"
	"encoding/json"
	"io"
	"os"
	"path"
	"strings"
	"testing"
	"time"
)

func TestGalletto(t *testing.T) {
	q := checked(unhex("80 10 F1 02 1A 80"))
	a := reply()
	a[3] = 0x5a
	a = checked(a[:len(a)-1])
	more := checked(unhex("82 10 F1 1A 96"))
	series := bytes.Repeat(bytes.Join([][]byte{q, a, more, checked(unhex("83 F1 10 5A 96 01"))}, nil), 4)
	var id recognizer
	for i := range series {
		id.accept(time.Duration(i)*time.Millisecond, series[i:i+1])
	}
	if id.Matches != 4 || !id.Confirmed || id.Request != "1A 80" || id.Requests != 8 {
		t.Fatal(id.evidence)
	}
	for _, wire := range [][]byte{bytes.Join([][]byte{more, a}, nil), bytes.Join([][]byte{q, reply()}, nil), bytes.Join([][]byte{query, a}, nil), q, a, series[:len(q)+len(a)-1]} {
		if review(wire).Matches != 0 {
			t.Fatal("mismatched or missing pair")
		}
	}
	var late recognizer
	late.accept(0, q)
	late.accept(4*time.Second, a)
	if late.Confirmed {
		t.Fatal("late response")
	}
}
func TestNoPartialImage(t *testing.T) {
	block := checked(append(unhex("80 01 10 36 76 21 40 00 00 30"), make([]byte, 48)...))
	if r := review(block); r.Records != 1 || r.Image != nil {
		t.Fatal(r)
	}
	block[20] ^= 1
	if r := review(block); r.Records != 0 || r.Image != nil {
		t.Fatal(r)
	}
}

// Replay the owner's private ZIP in memory when explicitly provided. No device I/O.
func TestPrivateSession(t *testing.T) {
	name := os.Getenv("KLINE_SESSION_ZIP")
	if name == "" {
		t.Skip("No private archive supplied")
	}
	z, e := zip.OpenReader(name)
	if e != nil {
		t.Fatal(e)
	}
	defer z.Close()
	files := map[string][]byte{}
	for _, f := range z.File {
		if f.FileInfo().IsDir() {
			continue
		}
		in, e := f.Open()
		if e != nil {
			t.Fatal(e)
		}
		b, e := io.ReadAll(io.LimitReader(in, 4<<20))
		in.Close()
		if e != nil {
			t.Fatal(e)
		}
		files[f.Name] = b
	}
	ref := files["59F-Lab-logs/flash snff"]
	sessions, full, matches := 0, 0, 0
	for n, b := range files {
		if !strings.HasSuffix(n, "/stream.raw") {
			continue
		}
		sessions++
		r := review(b)
		var id recognizer
		dec := json.NewDecoder(bytes.NewReader(files[path.Dir(n)+"/timeline.jsonl"]))
		var pos int64
		for dec.More() {
			var e event
			if er := dec.Decode(&e); er != nil {
				t.Fatal(er)
			}
			if e.Kind != "rx" {
				continue
			}
			if pos != e.Offset || e.Length < 0 || pos+int64(e.Length) > int64(len(b)) {
				t.Fatal("offset mismatch")
			}
			pos += int64(e.Length)
			if e.Length > 0 {
				id.accept(time.Duration(e.US)*time.Microsecond, b[e.Offset:pos])
			}
		}
		if pos != int64(len(b)) || id.Matches != r.Matches {
			t.Fatal("timeline mismatch")
		}
		matches += id.Matches
		switch len(b) {
		case 592:
			if id.Matches != 4 || id.Request != "1A 80" || r.Records != 0 {
				t.Fatal(id.evidence)
			}
		case 377692:
			full++
			if id.Matches != 1 || id.Request != "1A 80" || r.Records != 5472 || r.Groups != 16 || r.Payload != 262144 || len(r.Image) != 327680 || !bytes.Equal(r.Image, ref) {
				t.Fatal(id.evidence, r.Detail, r.Records)
			}
			for _, cut := range []int{20, 512, 300000, 377689} {
				if review(b[:cut]).Image != nil {
					t.Fatal("truncated stream")
				}
			}
			corrupt := bytes.Clone(b)
			corrupt[369] ^= 1
			if review(corrupt).Image != nil {
				t.Fatal("bad frame")
			}
			corrupt[417] = b[417] + (corrupt[369] - b[369])
			if result := review(corrupt); result.Image != nil || result.Digest == "" {
				t.Fatal("wrong content with intact frame checksum")
			}
		default:
			if r.Image != nil || id.Matches != 0 {
				t.Fatal("unexpected match")
			}
		}
	}
	if sessions != 9 || full != 1 || matches != 5 {
		t.Fatal(sessions, full, matches)
	}
	t.Log("Nine streams, five timed ID matches, 5472 checked payloads, byte-exact same-session export")
}
