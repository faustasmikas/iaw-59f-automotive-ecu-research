//go:build windows && amd64

package main

import (
	"errors"
	"fmt"
	"syscall"
	"unsafe"
)

// Win32 DCB, matching the layout used by the existing serial transport.
type driverDCB struct {
	Length, Baud, Flags                                uint32
	Reserved, XonLim, XoffLim                          uint16
	ByteSize, Parity, Stop, Xon, Xoff, Err, EOF, Event byte
	Reserved1                                          uint16
}
type usbSettings struct {
	port          winPort
	old           driverDCB
	savedTimeouts *[5]uint32
}

func (s *usbSettings) read() (driverDCB, error) {
	var d driverDCB
	d.Length = uint32(unsafe.Sizeof(d))
	err := s.port.call("GetCommState", uintptr(unsafe.Pointer(&d)))
	return d, err
}
func (s *usbSettings) set(d driverDCB) error {
	return s.port.call("SetCommState", uintptr(unsafe.Pointer(&d)))
}
func (s *usbSettings) checkRate(v uint32) (uint32, error) {
	d := s.old
	d.Baud = v
	if err := s.set(d); err != nil {
		return 0, err
	}
	state, err := s.read()
	return state.Baud, err
}
func (s *usbSettings) restore() error {
	err := s.set(s.old)
	if s.savedTimeouts != nil {
		err = errors.Join(err, s.port.call("SetCommTimeouts", uintptr(unsafe.Pointer(s.savedTimeouts))))
	}
	return err
}
func (s *usbSettings) Close() error { return s.port.Close() }
func openSettings(name string) (driverSettings, error) {
	if !validPort.MatchString(name) {
		return nil, fmt.Errorf("Use a local COM port")
	}
	fn, _ := syscall.UTF16PtrFromString("\\\\.\\" + name)
	h, e := syscall.CreateFile(fn, syscall.GENERIC_READ|syscall.GENERIC_WRITE, 0, nil, syscall.OPEN_EXISTING, 0, 0)
	if e != nil {
		return nil, e
	}
	s := &usbSettings{port: winPort{h}}
	if s.old, e = s.read(); e != nil {
		s.Close()
		return nil, e
	}
	return s, nil
}

// Use synchronous raw 8N1. Save timeouts once before changing them.
func (s *usbSettings) setupEcho(rate uint32) (uint32, error) {
	if s.savedTimeouts == nil {
		var old [5]uint32
		if err := s.port.call("GetCommTimeouts", uintptr(unsafe.Pointer(&old))); err != nil {
			return 0, err
		}
		s.savedTimeouts = &old
		limits := [5]uint32{2, 0, 12, 0, 450}
		if err := s.port.call("SetCommTimeouts", uintptr(unsafe.Pointer(&limits))); err != nil {
			return 0, err
		}
	}
	cfg := driverDCB{Length: 28, Baud: rate, Flags: 1, ByteSize: 8, Xon: 17, Xoff: 19}
	if err := s.set(cfg); err != nil {
		return 0, err
	}
	d, err := s.read()
	return d.Baud, err
}
