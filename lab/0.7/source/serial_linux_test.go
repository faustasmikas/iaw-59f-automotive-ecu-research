//go:build linux && amd64

package main

import (
	"bytes"
	"fmt"
	"io"
	"os"
	"syscall"
	"testing"
	"time"
	"unsafe"
)

func TestLiveTransportOnPTY(t *testing.T) {
	fd, e := syscall.Open("/dev/ptmx", syscall.O_RDWR|syscall.O_NOCTTY|syscall.O_CLOEXEC, 0)
	if e != nil {
		t.Skip("No pseudoterminal available", e)
	}
	master := os.NewFile(uintptr(fd), "pty")
	defer master.Close()
	var unlock, idx uint32
	if e = linuxPort(fd).ctl(0x40045431, uintptr(unsafe.Pointer(&unlock))); e != nil {
		t.Fatal(e)
	}
	if e = linuxPort(fd).ctl(0x80045430, uintptr(unsafe.Pointer(&idx))); e != nil {
		t.Fatal(e)
	}
	s, e := openTTY(fmt.Sprintf("/dev/pts/%d", idx))
	if e != nil {
		t.Fatal(e)
	}
	defer s.Close()
	done := make(chan error, 1)
	go func() {
		mock := &demoLine{echo: true}
		for _, expected := range [][]byte{start(), identify()} {
			packet := make([]byte, len(expected))
			_, e := io.ReadFull(master, packet)
			if e != nil || !bytes.Equal(packet, expected) {
				done <- fmt.Errorf("serial read %x %v", packet, e)
				return
			}
			if e = mock.Send(packet); e != nil {
				done <- e
				return
			}
			var reply [5]byte
			for len(mock.buf) > 0 {
				n, _ := mock.Receive(reply[:])
				if _, e = master.Write(reply[:n]); e != nil {
					done <- e
					return
				}
				time.Sleep(time.Millisecond)
			}
		}
		done <- nil
	}()
	result := newResult("pty")
	if e = trial(s, result, time.Sleep); e != nil {
		t.Fatal(e)
	}
	if e = <-done; e != nil || result.Family != "59FM3" {
		t.Fatal(e, result)
	}
}
