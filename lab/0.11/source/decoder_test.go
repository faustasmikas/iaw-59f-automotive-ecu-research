package main

import (
	"bytes"
	"io"
	"net/http/httptest"
	"strings"
	"testing"
	"testing/iotest"
)

func TestDecoderStream(t *testing.T) {
	if rxImage != 311296 || rxPayload != 245760 || rxStream != 292455 || rxCount != 4245 {
		t.Fatal("incorrect transfer model")
	}
	data := rxExample()
	wire := rxFixture(data)
	if len(wire) != rxStream {
		t.Fatal(len(wire))
	}
	for _, r := range []io.Reader{bytes.NewReader(wire), iotest.OneByteReader(bytes.NewReader(wire)), iotest.DataErrReader(bytes.NewReader(wire))} {
		out, e := receiveDecoder(r)
		if e != nil || !bytes.Equal(out, data) {
			t.Fatal(e)
		}
	}
	for _, n := range []int{0, 7, 10, 68, 69, 69 * 282, 69*282 + 38, rxStream - 1} {
		if b, e := receiveDecoder(bytes.NewReader(wire[:n])); e == nil || b != nil {
			t.Fatalf("truncation at %d", n)
		}
	}
	if b, e := receiveDecoder(bytes.NewReader(append(bytes.Clone(wire), 1))); e == nil || b != nil {
		t.Fatal("trailing bytes accepted")
	}
	for i := 0; i < rxGroups; i++ {
		for _, pos := range []int{0, 10, 68, 282*69 + 10, 282*69 + 38} {
			n := i*(rxStream/rxGroups) + pos
			wire[n] ^= 1
			if b, e := receiveDecoder(bytes.NewReader(wire)); e == nil || b != nil {
				t.Fatalf("corruption at %d", n)
			}
			wire[n] ^= 1
		}
	}
}

func mockDecoderData() []byte {
	image := rxProject(rxExample())
	copy(image[0x43f8d:], targetRecord[42:47])
	copy(image[0x43f92:], []byte{0xaa, 0x55, 0xcc, 0x33})
	copy(image[0x43f96:], targetRecord[23:33])
	copy(image[0x43fa0:], []byte{0xaa, 0x55, 0xcc, 0x33})
	copy(image[0x43fa4:], targetRecord[:11])
	copy(image[0x43fb8:], targetRecord[11:22])
	copy(image[0x43fc8:], targetRecord[36:42])
	return image
}

func TestDecoderReconstruction(t *testing.T) {
	for _, mode := range []string{"demo", "file"} {
		var input []byte
		if mode == "file" {
			input = mockDecoderData()
		}
		out, err := reviewDecoder(mode, input)
		if err != nil {
			t.Fatal(err)
		}
		r := out.Report
		if len(r.Checks) != 4 || out.First != nil || out.Rest != nil || len(r.Sections) != 15 || r.Sections[1].FileOffset != 0x14000 || r.Sections[14].FileOffset != 0x48000 || r.FrameCount != 4245 {
			t.Fatal("wrong replay")
		}
		if mode == "file" && (!r.TargetFields || r.LayoutSHA256 != digest(input)) {
			t.Fatal("target")
		}
	}
	image := mockDecoderData()
	for _, i := range []int{0x4000, 0x13fff, 0x43f92, 0x43fa2, 0x43fb9} {
		image[i] ^= 1
		if result, err := reviewDecoder("file", image); err == nil || result != nil {
			t.Fatal("accepted invalid file", i)
		}
		image[i] ^= 1
	}
}

func TestDecoderComparison(t *testing.T) {
	image := mockDecoderData()
	data := append(bytes.Clone(image[:0x4000]), image[0x14000:]...)
	a := rxFixture(data)
	one, e := reviewDecoder("records", a)
	if e != nil || one.First != nil || one.Rest != nil {
		t.Fatal("single export")
	}
	b := bytes.Clone(a)
	b[3] ^= 1
	b[68] = sum(b[:68])
	pair := append(bytes.Clone(a), b...)
	got, e := reviewDecoder("pair", pair)
	if e != nil || !bytes.Equal(got.First, image[:0x4000]) || !bytes.Equal(got.Rest, image[0x14000:]) || got.Report.PayloadSHA256 != digest(data) {
		t.Fatal("paired input", e)
	}
	pair[len(pair)-1] ^= 1
	if out, e := reviewDecoder("pair", pair); out != nil || e == nil || !strings.Contains(e.Error(), "section 15") && !strings.Contains(e.Error(), "Section 15") {
		t.Fatal("bad last checksum", e)
	}
	data[len(data)-1] ^= 4
	if out, e := reviewDecoder("pair", append(a, rxFixture(data)...)); out != nil || e == nil || !strings.Contains(e.Error(), "differ") {
		t.Fatal("different payload", e)
	}
	data[0x43f96-rxFill+3] = '9'
	b = rxFixture(data)
	if out, e := reviewDecoder("pair", append(b, b...)); e != nil || out.Report.TargetFields || out.First != nil || out.Rest != nil {
		t.Fatal("different target", e)
	}
}

func TestDecoderLocalOnly(t *testing.T) {
	d := &desk{addr: "127.0.0.1:6427", key: "test"}
	for _, c := range []struct {
		mode, port, key string
		n, code         int
	}{
		{"demo", "", "test", 0, 200}, {"demo", "COM3", "test", 0, 400}, {"demo", "", "wrong", 0, 403},
		{"demo", "", "test", 1, 400}, {"file", "", "test", 0, 400}, {"records", "", "test", 2*rxStream + 1, 400},
		{"pair", "", "test", rxStream, 400}, {"invalid", "", "test", 0, 400},
	} {
		req := httptest.NewRequest("POST", "http://"+d.addr+"/decoder-receive", bytes.NewReader(make([]byte, c.n)))
		req.Header.Set("X-Lab-Key", c.key)
		req.Header.Set("X-Port", c.port)
		req.Header.Set("X-Lab-Input", c.mode)
		recorder := httptest.NewRecorder()
		d.ServeHTTP(recorder, req)
		if recorder.Code != c.code || strings.Contains(recorder.Body.String(), "\"First\"") || d.checked != nil {
			t.Fatalf("%v: %d", c, recorder.Code)
		}
	}
}
