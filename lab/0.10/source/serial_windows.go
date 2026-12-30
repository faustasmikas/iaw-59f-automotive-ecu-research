//go:build windows && amd64

package main

import (
	"fmt"
	"path/filepath"
	"regexp"
	"strings"
	"syscall"
	"unsafe"
)

var kernel = syscall.NewLazyDLL("kernel32.dll")
var validPort = regexp.MustCompile("^COM[1-9][0-9]{0,3}$")

type deviceInfo struct {
	Size     uint32
	Class    [16]byte
	Instance uint32
	Reserved uintptr
}

func devices() []Device {
	var path [512]uint16
	n, _, _ := kernel.NewProc("GetSystemDirectoryW").Call(uintptr(unsafe.Pointer(&path[0])), uintptr(len(path)))
	if n == 0 || n >= uintptr(len(path)) {
		return nil
	}
	api := syscall.NewLazyDLL(filepath.Join(syscall.UTF16ToString(path[:]), "setupapi.dll"))
	h, _, _ := api.NewProc("SetupDiGetClassDevsW").Call(0, 0, 0, 6)
	if h == ^uintptr(0) {
		return nil
	}
	defer api.NewProc("SetupDiDestroyDeviceInfoList").Call(h)
	var out []Device
	var d deviceInfo
	d.Size = uint32(unsafe.Sizeof(d))
	enum := api.NewProc("SetupDiEnumDeviceInfo")
	prop := api.NewProc("SetupDiGetDeviceRegistryPropertyW")
	reg := api.NewProc("SetupDiOpenDevRegKey")
	get := func(i uintptr) string {
		var buf [4096]uint16
		ok, _, _ := prop.Call(h, uintptr(unsafe.Pointer(&d)), i, 0, uintptr(unsafe.Pointer(&buf[0])), uintptr(unsafe.Sizeof(buf)), 0)
		if ok == 0 {
			return ""
		}
		return syscall.UTF16ToString(buf[:])
	}
	for i := uintptr(0); i < 16384; i++ {
		ok, _, _ := enum.Call(h, i, uintptr(unsafe.Pointer(&d)))
		if ok == 0 {
			break
		}
		hw := strings.ToUpper(get(1))
		cls := get(7)
		cable := strings.Contains(hw, "VID_0403") || strings.Contains(hw, "VID_1A86") || strings.Contains(hw, "VID_10C4") || strings.Contains(hw, "VID_067B")
		if !cable && !strings.EqualFold(cls, "Ports") {
			continue
		}
		name := get(12)
		if name == "" {
			name = get(0)
		}
		port := ""
		k, _, _ := reg.Call(h, uintptr(unsafe.Pointer(&d)), 1, 0, 1, 1)
		if k != ^uintptr(0) {
			var buf [64]uint16
			sz := uint32(unsafe.Sizeof(buf))
			field, _ := syscall.UTF16PtrFromString("PortName")
			e := syscall.RegQueryValueEx(syscall.Handle(k), field, nil, nil, (*byte)(unsafe.Pointer(&buf[0])), &sz)
			syscall.RegCloseKey(syscall.Handle(k))
			if e == nil {
				port = strings.ToUpper(syscall.UTF16ToString(buf[:]))
			}
		}
		if !validPort.MatchString(port) {
			port = ""
		}
		if port == "" && !cable {
			continue
		}
		parts := regexp.MustCompile("VID_([0-9A-F]{4})[+&]PID_([0-9A-F]{4})").FindStringSubmatch(hw)
		usb := ""
		if len(parts) == 3 {
			usb = parts[1] + ":" + parts[2]
		}
		out = append(out, Device{port, name, usb})
	}
	return out
}

type winPort struct{ h syscall.Handle }

//go:uintptrescapes
func (s winPort) call(op string, args ...uintptr) error {
	ok, _, e := kernel.NewProc(op).Call(append([]uintptr{uintptr(s.h)}, args...)...)
	if ok == 0 {
		return fmt.Errorf("%s: %w", op, e)
	}
	return nil
}
func openPort(name string) (line, error)   { return openSerial(name, 10400) }
func openLogger(name string) (line, error) { return openSerial(name, 921600) }
func openSerial(name string, baud uint32) (line, error) {
	if !validPort.MatchString(name) {
		return nil, fmt.Errorf("Use a local COM port")
	}
	fn, _ := syscall.UTF16PtrFromString("\\\\.\\" + name)
	h, e := syscall.CreateFile(fn, syscall.GENERIC_READ|syscall.GENERIC_WRITE, 0, nil, syscall.OPEN_EXISTING, 0, 0)
	if e != nil {
		return nil, e
	}
	s := winPort{h}
	// DCB is 28 bytes on Win64. The flags set fBinary only. Use synchronous 8N1 with flow control off.
	state := struct {
		Length, Baud, Flags                                uint32
		Reserved, XonLim, XoffLim                          uint16
		ByteSize, Parity, Stop, Xon, Xoff, Err, EOF, Event byte
		Reserved1                                          uint16
	}{Length: 28, Baud: baud, Flags: 1, ByteSize: 8, Xon: 17, Xoff: 19}
	e = s.call("SetCommState", uintptr(unsafe.Pointer(&state)))
	timeouts := [5]uint32{2, 0, 12, 0, 450}
	if e == nil {
		e = s.call("SetCommTimeouts", uintptr(unsafe.Pointer(&timeouts[0])))
	}
	if e != nil {
		s.Close()
		return nil, e
	}
	return s, nil
}
func (s winPort) Break(on bool) error {
	if on {
		return s.call("SetCommBreak")
	}
	return s.call("ClearCommBreak")
}
func (s winPort) Clear() error { return s.call("PurgeComm", 8) }
func (s winPort) Close() error { return syscall.CloseHandle(s.h) }
func (s winPort) Send(b []byte) error {
	var n uint32
	if e := syscall.WriteFile(s.h, b, &n, nil); e != nil {
		return e
	}
	if int(n) != len(b) {
		return fmt.Errorf("Short serial write")
	}
	return nil
}
func (s winPort) Receive(b []byte) (int, error) {
	var n uint32
	e := syscall.ReadFile(s.h, b, &n, nil)
	return int(n), e
}

func openBrowser(url string) {
	var path [512]uint16
	n, _, _ := kernel.NewProc("GetSystemDirectoryW").Call(uintptr(unsafe.Pointer(&path[0])), uintptr(len(path)))
	if n == 0 || n >= uintptr(len(path)) {
		return
	}
	sh := syscall.NewLazyDLL(filepath.Join(syscall.UTF16ToString(path[:]), "shell32.dll"))
	u, _ := syscall.UTF16PtrFromString(url)
	verb, _ := syscall.UTF16PtrFromString("open")
	sh.NewProc("ShellExecuteW").Call(0, uintptr(unsafe.Pointer(verb)), uintptr(unsafe.Pointer(u)), 0, 0, 1)
}
