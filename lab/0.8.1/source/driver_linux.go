//go:build linux && amd64

package main

import (
	"fmt"
	"syscall"
	"unsafe"
)

type rateTermios struct {
	I, O, C, L uint32
	Line       byte
	CC         [19]byte
	IS, OS     uint32
}
type usbSettings struct {
	port linuxPort
	old  rateTermios
}

func (s *usbSettings) read() (rateTermios, error) {
	var v rateTermios
	err := s.port.ctl(0x802c542a, uintptr(unsafe.Pointer(&v)))
	return v, err
}
func (s *usbSettings) set(v rateTermios) error {
	return s.port.ctl(0x402c542b, uintptr(unsafe.Pointer(&v)))
}
func (s *usbSettings) checkRate(v uint32) (uint32, error) {
	d := s.old
	d.C = (d.C &^ uint32(0x100f100f)) | 0x1000 // BOTHER, same input and output speed
	d.IS, d.OS = v, v
	if err := s.set(d); err != nil {
		return 0, err
	}
	state, err := s.read()
	return state.OS, err
}
func (s *usbSettings) restore() error { return s.set(s.old) }
func (s *usbSettings) Close() error {
	return s.port.Close()
}
func openSettings(name string) (driverSettings, error) {
	if !validPort.MatchString(name) {
		return nil, fmt.Errorf("Use a local USB serial port")
	}
	return openUSBSettings(name)
}
func openUSBSettings(name string) (driverSettings, error) {
	fd, e := syscall.Open(name, syscall.O_NOCTTY|syscall.O_RDWR|syscall.O_NONBLOCK|syscall.O_CLOEXEC, 0)
	if e != nil {
		return nil, e
	}
	s := &usbSettings{port: linuxPort(fd)}
	if e = s.port.ctl(syscall.TIOCEXCL, 0); e != nil {
		s.Close()
		return nil, e
	}
	if s.old, e = s.read(); e != nil {
		s.Close()
		return nil, e
	}
	return s, nil
}

// Use raw 8N1 with a bounded nonblocking read. Keep the saved termios for restore.
func (s *usbSettings) setupEcho(rate uint32) (uint32, error) {
	cfg := rateTermios{C: 0x1000 | syscall.CS8 | syscall.CREAD | syscall.CLOCAL, IS: rate, OS: rate}
	if err := s.set(cfg); err != nil {
		return 0, err
	}
	actual, err := s.read()
	return actual.OS, err
}
