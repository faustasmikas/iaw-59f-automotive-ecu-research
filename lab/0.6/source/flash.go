package main

// Experimental KWP2000 reads in the ordinary diagnostic session. There is no
// request editor. The only possible memory requests are the three header
// blocks and aligned blocks in the candidate calibration interval below.

import (
	"bytes"
	"context"
	"crypto/sha256"
	"errors"
	"fmt"
	"time"
)

const (
	headerStart = 0x047F80
	headerSize  = 80
	calStart    = 0x048000
	calEnd      = 0x04F220 // exclusive, just past the last object in the 1812 study
	blockSize   = 32
	calSize     = calEnd - calStart
	checkTTL    = 10 * time.Minute
)

var targetRecord = []byte("55181132   IAW59FHW303\x0018080MZ    \x00\x0059FM3 \x0D\x07\x8F\x19\x91")

var pendingShort = frame(0xf1, 0x10, 0x7f, 0x23, 0x78)
var pendingLong = func() []byte {
	b := []byte{0x80, 0xf1, 0x10, 3, 0x7f, 0x23, 0x78}
	return append(b, sum(b))
}()

// Accept up to three complete, checksummed response-pending frames. Leave
// the single final reply to parse(), including any partial packet. The raw
// transcript retains the echo and every intermediate frame.
func afterPending(raw, tx []byte) ([]byte, bool, error) {
	b := withoutEcho(raw, tx)
	for count := 0; ; count++ {
		switch {
		case bytes.HasPrefix(b, pendingShort):
			b = b[len(pendingShort):]
		case bytes.HasPrefix(b, pendingLong):
			b = b[len(pendingLong):]
		case count == 0:
			return raw, false, nil
		case bytes.HasPrefix(b, tx):
			return nil, false, errors.New("Unexpected second echo after response pending")
		default:
			return b, true, nil
		}
		if count >= 3 {
			return nil, false, errors.New("Too many pending replies (78). Stopped without retrying")
		}
	}
}

func flashQuery(address int) []byte {
	n := blockSize
	switch {
	case address == headerStart, address == headerStart+blockSize:
	case address == headerStart+2*blockSize:
		n = headerSize - 2*blockSize
	case address >= calStart && address <= calEnd-blockSize && address%blockSize == 0:
	default:
		return nil
	}
	return frame(0x10, 0xf1, 0x23, byte(address>>16), byte(address>>8), byte(address), byte(n))
}

func isFlashRead(tx []byte) bool {
	if len(tx) != 9 || tx[3] != 0x23 {
		return false
	}
	a := int(tx[4])<<16 | int(tx[5])<<8 | int(tx[6])
	return bytes.Equal(tx, flashQuery(a))
}

// These intervals describe an observed file layout, not a confirmed 1808
// memory map. Check each segment as soon as its last byte has arrived.
func matchHeader(b, id []byte) error {
	if len(id) != 61 || !bytes.HasPrefix(id, targetRecord) {
		return errors.New("Expected Fiat 55181132, 59F.M3 HW303, 1808-0MZ and the bench ISO and versions. Stopped before reading memory")
	}
	if len(b) != 0 && len(b) != blockSize && len(b) != 2*blockSize && len(b) != headerSize {
		return errors.New("Unexpected header coverage")
	}
	marker := []byte{0xaa, 0x55, 0xcc, 0x33}
	for _, f := range []struct {
		name   string
		offset int
		want   []byte
	}{
		{"ISO code", 0x0d, id[42:47]},
		{"software marker", 0x12, marker},
		{"software number", 0x16, id[23:33]},
		{"part marker", 0x20, marker},
		{"Fiat part number", 0x24, id[:11]},
		{"hardware prefix", 0x38, id[11:19]},
		{"hardware suffix", 0x40, id[19:22]},
		{"family", 0x48, id[36:42]},
	} {
		end := f.offset + len(f.want)
		if end <= len(b) && !bytes.Equal(b[f.offset:end], f.want) {
			return fmt.Errorf("Header %s mismatch at 0x%06X. The 1812 layout may not apply to this ECU", f.name, headerStart+f.offset)
		}
	}
	return nil
}

type flashCheck struct {
	port       string
	when       time.Time
	id, header []byte
}

func (c *flashCheck) valid(port string, now time.Time) bool {
	return c != nil && c.port == port && len(c.id) == 61 && len(c.header) == headerSize &&
		!now.Before(c.when) && now.Sub(c.when) < checkTTL && matchHeader(c.header, c.id) == nil
}

// Events before "complete" are evidence only. Downloadable data are emitted
// only after the port closes and both passes have succeeded.
type flashEvent struct {
	Kind, Time, Stage, Address, Code, Message string
	Requested, Received, Total                int
	ID                                        *Result
	Trace                                     []string
	Output                                    *flashOutput
}
type flashOutput struct {
	HeaderSHA256, CalibrationSHA256, HEX string
	Calibration                          []byte // JSON encodes this as base64. Empty on a header-only check.
}

type flashSession struct {
	ctx      context.Context
	wire     line
	pause    func(time.Duration)
	emit     func(flashEvent) error
	progress flashEvent
	id       *Result
}

func (s *flashSession) publish(kind string, trace []string) error {
	v := s.progress
	v.Kind, v.Trace = kind, trace
	v.Time = time.Now().UTC().Format(time.RFC3339Nano)
	if kind == "id" {
		v.ID = s.id
	}
	return s.emit(v)
}

func (s *flashSession) identify(port string, prior *flashCheck) error {
	s.id = newResult(port)
	err := trial(s.wire, s.id, s.pause)
	s.progress.Stage = s.id.Stage
	if err != nil {
		s.id.Error = err.Error()
	}
	if e := s.publish("id", nil); e != nil {
		return e
	}
	if err != nil {
		return err
	}
	s.progress.Stage = "Target check"
	if err := matchHeader(nil, s.id.idRecord); err != nil {
		return err
	}
	if prior != nil && !bytes.Equal(prior.id, s.id.idRecord) {
		return errors.New("Identification changed since the header check. Stopped before reading memory")
	}
	return nil
}

func (s *flashSession) read(address int) ([]byte, error) {
	tx := flashQuery(address)
	if tx == nil {
		return nil, errors.New("Outside the fixed read plan")
	}
	s.progress.Address = fmt.Sprintf("0x%06X", address)
	s.progress.Requested = int(tx[7])
	if err := s.ctx.Err(); err != nil {
		return nil, err
	}
	log := &Result{}
	p, err := exchange(s.wire, tx, log)
	if err == nil {
		// 63 has no address echo. Do not send another request with unread
		// input pending, or let a delayed duplicate count as the next block.
		err = s.checkQuiet(log)
	}
	if err == nil {
		s.progress.Received += len(p) - 1
	}
	if e := s.publish("block", log.Trace); e != nil {
		return nil, e
	}
	if err != nil {
		return nil, err
	}
	return p[1:], nil
}

func (s *flashSession) checkQuiet(log *Result) error {
	s.pause(60 * time.Millisecond)
	if err := s.ctx.Err(); err != nil {
		return err
	}
	var extra [280]byte
	n, err := s.wire.Receive(extra[:])
	if err != nil {
		return err
	}
	if n > 0 {
		log.Trace = append(log.Trace, fmt.Sprintf("EXTRA  % X", extra[:n]))
		return errors.New("Unexpected trailing serial data. Stopped before the next request")
	}
	return nil
}

func (s *flashSession) header(stage string, prior []byte) ([]byte, error) {
	s.progress.Stage = stage
	b := make([]byte, 0, headerSize)
	for len(b) < headerSize {
		p, err := s.read(headerStart + len(b))
		if err != nil {
			return nil, err
		}
		b = append(b, p...)
		if err := matchHeader(b, s.id.idRecord); err != nil {
			return nil, err
		}
		if prior != nil && !bytes.HasPrefix(prior, b) {
			return nil, errors.New("Header bytes changed between reads. No image was released")
		}
	}
	return b, nil
}

func (s *flashSession) calibration() ([]byte, error) {
	first := make([]byte, calSize)
	s.progress.Stage = "Calibration A"
	for off := 0; off < calSize; off += blockSize {
		p, err := s.read(calStart + off)
		if err != nil {
			return nil, err
		}
		copy(first[off:], p)
	}
	if !hasContent(first) {
		return nil, errors.New("Calibration contains only blank bytes or a repeated block. Check the memory layout")
	}
	// Reversing the request order helps expose sequential streams that ignore
	// addresses. Each comparison is against the same CPU address.
	s.progress.Stage = "Calibration B"
	for off := calSize - blockSize; off >= 0; off -= blockSize {
		p, err := s.read(calStart + off)
		if err != nil {
			return nil, err
		}
		for i, v := range p {
			if first[off+i] != v {
				return nil, fmt.Errorf("Calibration passes differ at 0x%06X. No image was released", calStart+off+i)
			}
		}
	}
	return first, nil
}

func hasContent(b []byte) bool {
	if len(b) != calSize {
		return false
	}
	nonblank, different := false, false
	for i, v := range b {
		nonblank = nonblank || v != 0 && v != 0xff
		different = different || v != b[i%blockSize]
	}
	return nonblank && different
}

func (s *flashSession) run(port, scope string, prior *flashCheck) (*flashCheck, *flashOutput, error) {
	if scope != "header" && scope != "calibration" {
		return nil, nil, errors.New("Select a header check or calibration read")
	}
	if scope == "calibration" && !prior.valid(port, time.Now()) {
		return nil, nil, errors.New("First check the flash header on this port")
	}
	s.progress = flashEvent{Stage: "Identification", Total: 2 * headerSize}
	var reference []byte
	if scope == "calibration" {
		s.progress.Total += 2 * calSize
		reference = prior.header
	} else {
		prior = nil
	}
	if err := s.ctx.Err(); err != nil {
		return nil, nil, err
	}
	s.wire = cancellableLine{s.wire, s.ctx}
	if err := s.identify(port, prior); err != nil {
		return nil, nil, err
	}
	log := &Result{}
	if err := s.checkQuiet(log); err != nil {
		if len(log.Trace) > 0 {
			_ = s.publish("extra", log.Trace)
		}
		return nil, nil, err
	}
	header, err := s.header("Header A", reference)
	if err != nil {
		return nil, nil, err
	}
	var data []byte
	if scope == "calibration" {
		data, err = s.calibration()
		if err != nil {
			return nil, nil, err
		}
	}
	if _, err = s.header("Header B", header); err != nil {
		return nil, nil, err
	}
	if err = s.ctx.Err(); err != nil {
		return nil, nil, err
	}
	if s.progress.Received != s.progress.Total {
		return nil, nil, errors.New("Incomplete coverage")
	}
	output := &flashOutput{HeaderSHA256: digest(header), Calibration: data, HEX: addressedHEX(header, data)}
	if data != nil {
		output.CalibrationSHA256 = digest(data)
		return nil, output, nil
	}
	return &flashCheck{port: port, when: time.Now(), id: s.id.idRecord, header: header}, output, nil
}

func digest(data []byte) string { return fmt.Sprintf("%x", sha256.Sum256(data)) }

// Export captured bytes only. Both intervals share upper address 0x0004.
// Emit no records for the gap, the low bank or the earlier program area.
func addressedHEX(header, data []byte) string {
	var out bytes.Buffer
	record := func(kind byte, address int, b []byte) {
		line := []byte{byte(len(b)), byte(address >> 8), byte(address), kind}
		line = append(line, b...)
		fmt.Fprintf(&out, ":%X%02X\r\n", line, -sum(line))
	}
	record(4, 0, []byte{0, headerStart >> 16})
	for _, part := range []struct {
		base    int
		payload []byte
	}{{headerStart, header}, {calStart, data}} {
		for off := 0; off < len(part.payload); off += 16 {
			record(0, part.base+off, part.payload[off:min(off+16, len(part.payload))])
		}
	}
	record(1, 0, nil)
	return out.String()
}
