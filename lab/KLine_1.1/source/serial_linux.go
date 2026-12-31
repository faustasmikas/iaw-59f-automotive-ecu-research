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

func openBrowser(_ string) {}
func openRX(name string, baud uint32) (receiver, error) {
	if !validPort.MatchString(name) {
		return nil, fmt.Errorf("Select the KKL USB serial device")
	}
	return openTTY(name, baud)
}
func openTTY(name string, baud uint32) (receiver, error) {
	fd, e := syscall.Open(name, syscall.O_NOCTTY|syscall.O_RDONLY|syscall.O_NONBLOCK|syscall.O_CLOEXEC|syscall.O_NOFOLLOW, 0)
	if e != nil {
		return nil, e
	}
	s := linuxPort(fd)
	fail := func(err error) (receiver, error) { s.Close(); return nil, err }
	if e = s.ctl(syscall.TIOCEXCL, 0); e != nil {
		return fail(e)
	}
	type termios2 struct {
		I, O, C, L uint32
		Line       byte
		CC         [19]byte
		IS, OS     uint32
	}
	// Linux amd64 TCSETS2 and TCGETS2. Raw input. No line discipline echo or flow control.
	t := termios2{C: 0x1000 | syscall.CS8 | syscall.CREAD | syscall.CLOCAL, IS: baud, OS: baud}
	t.CC[syscall.VMIN] = 1
	if e = s.ctl(0x402c542b, uintptr(unsafe.Pointer(&t))); e != nil {
		return fail(e)
	}
	var check termios2
	if e = s.ctl(0x802c542a, uintptr(unsafe.Pointer(&check))); e != nil {
		return fail(e)
	}
	if check.OS != baud || check.IS != baud || check.I != 0 || check.L != 0 || check.O != 0 || check.C&(syscall.CSIZE|syscall.PARENB|syscall.CSTOPB|0x80000000) != syscall.CS8 {
		return fail(fmt.Errorf("Driver did not confirm raw receive settings at %d baud", baud))
	}
	return s, nil
}
func (s linuxPort) Close() error { return syscall.Close(int(s)) }
func (s linuxPort) Receive(b []byte) (int, uint32, error) {
	p := struct {
		FD              int32
		Events, Revents int16
	}{int32(s), 1, 0}
	n, _, e := syscall.Syscall(syscall.SYS_POLL, uintptr(unsafe.Pointer(&p)), 1, 40)
	if e == syscall.EINTR {
		return 0, 0, nil
	}
	if e != 0 {
		return 0, 0, e
	}
	if n == 0 {
		return 0, 0, nil
	}
	if p.Revents&1 == 0 {
		return 0, 0, fmt.Errorf("Serial port disconnected")
	}
	m, err := syscall.Read(int(s), b)
	if err == syscall.EAGAIN || err == syscall.EINTR {
		return 0, 0, nil
	}
	if err == nil && m == 0 {
		err = fmt.Errorf("End of serial input")
	}
	if m < 0 {
		m = 0
	}
	return m, 0, err
}
