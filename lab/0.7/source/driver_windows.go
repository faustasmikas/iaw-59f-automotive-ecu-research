//go:build windows && amd64

package main

import (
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
	port winPort
	old  driverDCB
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
func (s *usbSettings) restore() error { return s.set(s.old) }
func (s *usbSettings) Close() error   { return s.port.Close() }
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
