package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"runtime"
	"strings"
	"syscall"
	"testing"
)

// All data in the fixtures are synthetic. The fourteen-byte private suffix
// must participate in the comparison without appearing in a link report.
var recordForTest = append(bytes.Clone(targetRecord), []byte("PRIVATE-123456")...)

func testPort() string {
	if runtime.GOOS == "windows" {
		return "COM3"
	}
	return "/dev/ttyUSB42"
}

func testDevices() []Device {
	return []Device{{"", "USB bridge", "0403:6001"}, {testPort(), "name not for export", "0403:6001"},
		{testPort(), "duplicate", "0403:6001"}, {"COM0", "invalid", "0403:6001"}, {"COM5", "wrong", "1A86:7523"}}
}

type linkFixture struct {
	mode         string
	data         []byte
	sent, closed int
}

func (l *linkFixture) Send(tx []byte) error {
	l.sent++
	var reply []byte
	if l.sent == 1 {
		if !bytes.Equal(tx, []byte{0x81, 0x10, 0xf1, 0x81, 3}) {
			return errors.New("bad start")
		}
		reply = frame(0xf1, 0x10, 0xc1, 0xef, 0x8f)
	} else {
		if l.sent > 4 || !bytes.Equal(tx, []byte{0x82, 0x10, 0xf1, 0x21, 0x80, 0x24}) {
			return errors.New("bad ID request")
		}
		id := bytes.Clone(recordForTest)
		if l.mode == "other" {
			id[23] ^= 1
		}
		if l.mode == "changed" && l.sent == 3 {
			id[60] ^= 1
		}
		reply = frame(0xf1, 0x10, append([]byte{0x61, 0x80}, id...)...)
		switch l.mode {
		case "checksum":
			reply[len(reply)-1] ^= 1
		case "refused":
			reply = frame(0xf1, 0x10, 0x7f, 0x21, 0x11)
		case "send":
			return fmt.Errorf("private driver text: %w", syscall.Errno(31))
		case "echo":
			reply = nil
		}
	}
	if l.mode != "noecho" {
		l.data = append(l.data, tx...)
	}
	l.data = append(l.data, reply...)
	return nil
}
func (l *linkFixture) Receive(b []byte) (int, error) {
	if l.mode == "rx" {
		return 0, errors.New("private driver text")
	}
	n := copy(b, l.data[:min(len(l.data), 2)])
	l.data = l.data[n:]
	return n, nil
}
func (l *linkFixture) Close() error {
	l.closed++
	if l.mode == "close" {
		return errors.New("private driver text")
	}
	return nil
}
func (l *linkFixture) Clear() error {
	if l.mode == "clear" {
		return errors.New("private driver text")
	}
	return nil
}
func (l *linkFixture) Break(on bool) error {
	if l.mode == "break" && !on {
		return errors.New("private driver text")
	}
	return nil
}
func (l *linkFixture) open(port string) (line, error) {
	if port != testPort() {
		return nil, errors.New("wrong port")
	}
	return l, nil
}

func TestConnectionStopAndPrivacy(t *testing.T) {
	for _, c := range []struct {
		mode           string
		count, matches int
		outcome        string
	}{
		{"echoed", 4, 3, "PASS"}, {"noecho", 4, 3, "PASS"}, {"other", 2, 0, "differs"},
		{"changed", 3, 1, "changed"}, {"checksum", 2, 0, "checksum"}, {"refused", 2, 0, "code 11"},
		{"echo", 2, 0, "echo only"}, {"send", 2, 0, "send failed"}, {"rx", 1, 0, "receive failed"},
		{"clear", 0, 0, "initialize"}, {"break", 0, 0, "initialize"}, {"close", 4, 3, "close"},
	} {
		t.Run(c.mode, func(t *testing.T) {
			l := &linkFixture{mode: c.mode}
			r := newLink(testDevices())
			r.run(testPort(), testDevices(), l.open, noWait)
			if l.sent != c.count || l.closed != 1 || r.MatchingIDs != c.matches || len(r.Exchanges) != c.count || len(r.Ports) != 1 {
				t.Fatal(r)
			}
			if (r.Status == "PASS") != (c.outcome == "PASS") || !strings.Contains(r.Status+" "+r.Result, c.outcome) {
				t.Fatal(r)
			}
			raw, _ := json.Marshal(r)
			for _, bad := range []string{"PRIVATE", "private driver text", "name not for export", "Trace", "ProgrammingDate", "SIMULATION"} {
				if bytes.Contains(raw, []byte(bad)) {
					t.Error("private text leaked", bad)
				}
			}
			if r.Status == "PASS" {
				for i, step := range r.Exchanges {
					if !step.ChecksumValid || step.Echo != (c.mode != "noecho") || step.ReplyBytes != []int{7, 67, 67, 67}[i] {
						t.Fatal(step)
					}
				}
			}
			if c.mode == "send" && r.OSCode != 31 {
				t.Fatal("numeric error lost")
			}
		})
	}
}

func TestIDOnlyGuard(t *testing.T) {
	raw := &linkFixture{}
	l := &checkLine{line: raw}
	for _, tx := range [][]byte{identify(), faultQuery(), flashQuery(headerStart), functional(0x81), {0}} {
		if l.Send(tx) == nil || raw.sent != 0 {
			t.Fatal("accepted unexpected request")
		}
	}
	if l.Send(start()) != nil || l.Send(start()) == nil {
		t.Fatal("start sequence")
	}
	for i := 0; i < 3; i++ {
		if l.Send(identify()) != nil {
			t.Fatal("ID sequence")
		}
	}
	if l.Send(identify()) == nil || raw.sent != 4 {
		t.Fatal("unexpected repeat")
	}
}

func TestConsole(t *testing.T) {
	dir := t.TempDir()
	var out bytes.Buffer
	forbidden := func(string) (line, error) { t.Fatal("unexpected serial access"); return nil, nil }
	for _, input := range []string{"", "\n", "COM0\n", "COM5\n", testPort() + "/../tmp\n"} {
		if checkConsole(strings.NewReader(input), &out, dir, adapter{testDevices, forbidden, noWait}) != 2 {
			t.Fatal("expected cancelled")
		}
	}
	if files, _ := os.ReadDir(dir); len(files) != 0 {
		t.Fatal("wrote on cancel")
	}
	for i := 1; i <= 2; i++ {
		f := &linkFixture{}
		if checkConsole(strings.NewReader(testPort()+"\n\n"), &out, dir, adapter{testDevices, f.open, noWait}) != 0 {
			t.Fatal(out.String())
		}
		name := filepath.Join(dir, fmt.Sprintf("59F-KKL-test-%03d.json", i))
		data, err := os.ReadFile(name)
		var r linkReport
		if err != nil || json.Unmarshal(data, &r) != nil || r.Status != "PASS" || f.closed != 1 {
			t.Fatal(err)
		}
	}
	empty := func() []Device { return nil }
	if checkConsole(strings.NewReader("\n"), &out, dir, adapter{empty, forbidden, noWait}) != 1 {
		t.Fatal("missing cable")
	}
	r := newLink(testDevices())
	r.run(testPort(), nil, forbidden, noWait)
	if r.Status != "STOPPED" || r.Stage != "Confirm port" {
		t.Fatal("port disappeared")
	}
	if checkConsole(strings.NewReader("\n"), &out, filepath.Join(dir, "missing"), adapter{empty, forbidden, noWait}) != 3 || !strings.Contains(out.String(), "Copy the following report") {
		t.Fatal("missing fallback")
	}
}

func TestConnectionRouteGuards(t *testing.T) {
	d := &desk{addr: "127.0.0.1:1234", key: "test"}
	for _, c := range []struct {
		url, ok, body, key string
		want               int
	}{
		{"/connection", "", "", "test", 400}, {"/connection?port=COM3", "yes", "", "test", 400},
		{"/connection", "yes", "custom", "test", 400}, {"/connection", "yes", "", "", 403},
		{"/review-header", "", "bad", "test", 400}, {"/review-header", "", "bad", "", 403},
	} {
		q := httptest.NewRequest(http.MethodPost, "http://"+d.addr+c.url, strings.NewReader(c.body))
		q.Header.Set("X-Port", testPort())
		q.Header.Set("X-Bench-Verified", c.ok)
		q.Header.Set("X-Lab-Key", c.key)
		out := httptest.NewRecorder()
		d.ServeHTTP(out, q)
		if out.Code != c.want {
			t.Fatal(c.url, out.Code)
		}
	}
}
