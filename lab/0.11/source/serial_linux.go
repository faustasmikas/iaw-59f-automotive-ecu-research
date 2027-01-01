//go:build linux && amd64

package main

import (
	"fmt"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"syscall"
	"unsafe"
)

var validPort = regexp.MustCompile("^/dev/tty(USB|ACM)[0-9]+$")

func devices() []Device {
	var out []Device
	for _, mask := range []string{"/dev/ttyUSB*", "/dev/ttyACM*"} {
		names, _ := filepath.Glob(mask)
		for _, name := range names {
			if !validPort.MatchString(name) {
				continue
			}
			d := Device{name, "Serial port", ""}
			p, _ := filepath.EvalSymlinks("/sys/class/tty/" + filepath.Base(name) + "/device")
			for p != "/" && p != "." && p != "" {
				read := func(k string) string { b, _ := os.ReadFile(filepath.Join(p, k)); return strings.TrimSpace(string(b)) }
				if v := read("idVendor"); v != "" {
					d.USB = strings.ToUpper(v + ":" + read("idProduct"))
					d.Name = read("product")
					break
				}
				p = filepath.Dir(p)
			}
			out = append(out, d)
		}
	}
	return out
}

type linuxPort int

//go:uintptrescapes
func (s linuxPort) ctl(op, v uintptr) error {
	_, _, e := syscall.Syscall(syscall.SYS_IOCTL, uintptr(s), op, v)
	if e != 0 {
		return e
	}
	return nil
}
func openPort(name string) (line, error) {
	if !validPort.MatchString(name) {
		return nil, fmt.Errorf("Use a local USB serial port")
	}
	return openTTY(name)
}
func openTTY(name string) (line, error) { return openTTYRate(name, 10400) }
func openLogger(name string) (line, error) {
	if !validPort.MatchString(name) {
		return nil, fmt.Errorf("Use a USB serial logger")
	}
	return openTTYRate(name, 921600)
}
func openTTYRate(name string, baud uint32) (line, error) {
	fd, e := syscall.Open(name, syscall.O_NOCTTY|syscall.O_RDWR|syscall.O_NONBLOCK|syscall.O_CLOEXEC, 0)
	if e != nil {
		return nil, e
	}
	s := linuxPort(fd)
	fail := func(e error) (line, error) { s.Close(); return nil, e }
	if e = s.ctl(syscall.TIOCEXCL, 0); e != nil {
		return fail(e)
	}
	type termios2 struct {
		I, O, C, L uint32
		Line       byte
		CC         [19]byte
		IS, OS     uint32
	}
	// BOTHER selects a custom baud rate on Linux amd64.
	t := termios2{C: 0x1000 | syscall.CS8 | syscall.CREAD | syscall.CLOCAL, IS: baud, OS: baud}
	if e = s.ctl(0x402c542b, uintptr(unsafe.Pointer(&t))); e != nil {
		return fail(e)
	}
	var check termios2
	if e = s.ctl(0x802c542a, uintptr(unsafe.Pointer(&check))); e != nil {
		return fail(e)
	}
	if check.OS != baud {
		return fail(fmt.Errorf("Kernel reported %d baud", check.OS))
	}
	return s, nil
}
func (s linuxPort) Break(on bool) error {
	if on {
		return s.ctl(syscall.TIOCSBRK, 0)
	}
	return s.ctl(syscall.TIOCCBRK, 0)
}
func (s linuxPort) Clear() error { return s.ctl(0x540b, 0) }
func (s linuxPort) Close() error { return syscall.Close(int(s)) }
func (s linuxPort) Send(b []byte) error {
	n, e := syscall.Write(int(s), b)
	if e != nil {
		return e
	}
	if n != len(b) {
		return fmt.Errorf("Short serial write")
	}
	return nil
}
func (s linuxPort) Receive(b []byte) (int, error) {
	n, e := syscall.Read(int(s), b)
	if e == syscall.EAGAIN {
		return 0, nil
	}
	return n, e
}

// Linux prints a URL for the local browser.
func openBrowser(_ string) {}
