//go:build linux && amd64

package main

import (
	"bytes"
	"fmt"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"syscall"
	"testing"
	"time"
	"unsafe"
)

func TestPTY(t *testing.T) {
	fd, e := syscall.Open("/dev/ptmx", syscall.O_RDWR|syscall.O_NOCTTY|syscall.O_CLOEXEC|syscall.O_NONBLOCK, 0)
	if e != nil {
		t.Skip("No virtual serial device", e)
	}
	defer syscall.Close(fd)
	var unlock, idx uint32
	for op, v := range map[uintptr]*uint32{0x40045431: &unlock, 0x80045430: &idx} {
		if e = linuxPort(fd).ctl(op, uintptr(unsafe.Pointer(v))); e != nil {
			t.Fatal(e)
		}
	}
	rx, e := openTTY(fmt.Sprintf("/dev/pts/%d", idx), 10400)
	if e != nil {
		t.Fatal(e)
	}
	fl, _, err := syscall.Syscall(syscall.SYS_FCNTL, uintptr(rx.(linuxPort)), syscall.F_GETFL, 0)
	if err != 0 || fl&syscall.O_ACCMODE != syscall.O_RDONLY {
		t.Fatal("port not read-only")
	}
	a := &app{root: t.TempDir()}
	j, e := start(a.root, config{"virtual", 10400, true}, func(string, uint32) (receiver, error) { return rx, nil })
	if e != nil {
		t.Fatal(e)
	}
	a.current = j
	defer a.shutdown()
	wait := func(done func(status) bool) {
		end := time.Now().Add(2 * time.Second)
		for !done(j.snapshot()) {
			if time.Now().After(end) {
				t.Fatal("timeout", j.snapshot())
			}
			time.Sleep(time.Millisecond)
		}
	}
	wire := append(bytes.Clone(query), reply()...)
	if n, e := syscall.Write(fd, wire); n != len(wire) || e != nil {
		t.Fatal(n, e)
	}
	wait(func(s status) bool { return s.Confirmed })
	j.mark <- struct{}{}
	wait(func(s status) bool { return s.Marked })
	more := make([]byte, 1024)
	for i := range more {
		more[i] = byte(i)
	}
	if n, e := syscall.Write(fd, more); n != len(more) || e != nil {
		t.Fatal(n, e)
	}
	wait(func(s status) bool { return s.Bytes == int64(len(more)+len(wire)) })
	var check [4096]byte
	if n, e := syscall.Read(fd, check[:]); n > 0 || e != syscall.EAGAIN {
		t.Fatal("Unexpected output", n, e)
	}
	a.shutdown()
	s := j.snapshot()
	if s.Running || s.Error != "" || s.MarkOffset != int64(len(wire)) || !s.Confirmed || s.Frames != 2 {
		t.Fatal(s)
	}
	b, e := os.ReadFile(filepath.Join(s.Folder, "stream.raw"))
	if e != nil || !bytes.Equal(b, append(wire, more...)) {
		t.Fatal(e)
	}
}

// Optional browser test server. This code is omitted from both release executables.
func TestVirtualUI(t *testing.T) {
	root := os.Getenv("KLINE_TEST_UI")
	if root == "" {
		t.Skip("Only used by test_ui.py")
	}
	master, err := os.OpenFile("/dev/ptmx", syscall.O_RDWR|syscall.O_NOCTTY, 0)
	if err != nil {
		t.Fatal(err)
	}
	defer master.Close()
	fd := linuxPort(master.Fd())
	var unlock, idx uint32
	if err = fd.ctl(0x40045431, uintptr(unsafe.Pointer(&unlock))); err != nil {
		t.Fatal(err)
	}
	if err = fd.ctl(0x80045430, uintptr(unsafe.Pointer(&idx))); err != nil {
		t.Fatal(err)
	}
	a := &app{root: root, key: "offline-test", list: func() []Device { return []Device{{"PTY", "Virtual receiver", "TEST"}} }, open: func(_ string, baud uint32) (receiver, error) { return openTTY(fmt.Sprintf("/dev/pts/%d", idx), baud) }}
	server := httptest.NewUnstartedServer(a)
	a.host = server.Listener.Addr().String()
	server.Start()
	defer server.Close()
	defer a.shutdown()
	fmt.Println(server.URL + "/#" + a.key)
	var cmd string
	for {
		if _, e := fmt.Fscanln(os.Stdin, &cmd); e != nil {
			return
		}
		var data []byte
		switch strings.TrimSpace(cmd) {
		case "noise":
			data = []byte{0}
		case "query":
			data = query
		case "answer":
			data = reply()
		case "rest":
			data = bytes.Repeat([]byte{0, 17, 19, 255, 13, 10}, 1024)
		default:
			return
		}
		if _, e := master.Write(data); e != nil {
			t.Fatal(e)
		}
	}
}
