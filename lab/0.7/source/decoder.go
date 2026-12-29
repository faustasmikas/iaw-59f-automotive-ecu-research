package main

// Receive-only, offline model of the Decoder v5.5 304 KiB path. No access
// to a serial port, session control, ECU requests or persistent storage.
import (
	"bytes"
	"encoding/binary"
	"errors"
	"fmt"
	"io"
)

const (
	rxGroups    = 15
	rxGroupSize = 16 * 1024
	rxRegular   = 282
	rxBody      = 58
	rxTail      = 28
	rxPrefix    = 10
	rxCount     = rxGroups * (rxRegular + 1)
	rxPayload   = rxGroups * rxGroupSize
	rxFill      = 64 * 1024
	rxImage     = rxPayload + rxFill
	rxStream    = rxPayload + rxCount*(rxPrefix+1)
)

type rxSection struct {
	Number     int
	FileOffset int
	SHA256     string
}

type rxReport struct {
	Version, Source, Limits           string
	FrameCount, DataBytes, FillBytes  int
	Sections                          []rxSection
	PayloadSHA256, LayoutSHA256       string
	Software, Hardware, Part, Variant string
	TargetFields                      bool
	Attempts                          []string
	Checks                            []string
}

// Only the first block and the 14 following blocks are data. The hole
// appears exclusively in a temporary reconstruction for file comparison.
type rxOutput struct {
	Report      rxReport
	First, Rest []byte `json:",omitempty"`
}

func rxSize(i int) int {
	if i%(rxRegular+1) == rxRegular {
		return rxTail
	}
	return rxBody
}

func rxOffset(group int) int {
	if group == 0 {
		return 0
	}
	return group*rxGroupSize + rxFill
}

// Input contains only the ordered data records after transport separation.
// The 10 prefix bytes are checksummed but their semantics are unknown.
// Thus a matching sum cannot establish addresses, record order or origin.
func receiveDecoder(r io.Reader) ([]byte, error) {
	out := make([]byte, 0, rxPayload)
	var scratch [rxPrefix + rxBody + 1]byte
	for i := 0; i < rxCount; i++ {
		row := scratch[:rxPrefix+rxSize(i)+1]
		group, record := 1+i/(rxRegular+1), 1+i%(rxRegular+1)
		n, err := io.ReadFull(r, row)
		if err != nil {
			return nil, fmt.Errorf("Section %d, record %d: received %d of %d bytes", group, record, n, len(row))
		}
		if sum(row[:len(row)-1]) != row[len(row)-1] {
			return nil, fmt.Errorf("Section %d, record %d: checksum mismatch", group, record)
		}
		out = append(out, row[rxPrefix:len(row)-1]...)
	}
	if n, err := io.ReadFull(r, scratch[:1]); n != 0 || err != io.EOF {
		return nil, errors.New("Unexpected data or read failure after record 4245")
	}
	if len(out) != rxPayload {
		return nil, errors.New("Incomplete Decoder payload")
	}
	return out, nil
}

// Construct a synthetic record stream for a local test only. Prefix text
// is a test label, never a serial command or an inferred ECU header.
func rxFixture(payload []byte) []byte {
	wire := make([]byte, 0, rxStream)
	for i := 0; i < rxCount; i++ {
		start := len(wire)
		wire = append(wire, "LABSIM"...)
		wire = binary.BigEndian.AppendUint32(wire, uint32(i))
		n := rxSize(i)
		wire = append(wire, payload[:n]...)
		payload = payload[n:]
		wire = append(wire, sum(wire[start:]))
	}
	return wire
}

func rxProject(data []byte) []byte {
	img := make([]byte, rxImage)
	copy(img, data[:rxGroupSize])
	copy(img[rxOffset(1):], data[rxGroupSize:])
	return img
}

func rxExample() []byte {
	// All byte values, distinct patterns per section. No Fiat firmware.
	x := uint32(0x59f303)
	b := make([]byte, rxPayload)
	for i := range b {
		x ^= x << 13
		x ^= x >> 17
		x ^= x << 5
		b[i] = byte(x)
	}
	return b
}

func rxLabel(img []byte, rep *rxReport) error {
	// Validate the legacy representation independently of the stream checksum.
	marker := []byte{0xaa, 0x55, 0xcc, 0x33}
	if !bytes.Equal(img[0x43f92:0x43f96], marker) || !bytes.Equal(img[0x43fa0:0x43fa4], marker) {
		return errors.New("Expected both Decoder layout markers. This file may use a different format")
	}
	for _, field := range []struct {
		off, n int
		dst    *string
	}{
		{0x43f96, 10, &rep.Software}, {0x43fa4, 11, &rep.Part},
		{0x43fb8, 11, &rep.Hardware}, {0x43fc8, 6, &rep.Variant},
	} {
		raw := bytes.TrimRight(img[field.off:field.off+field.n], " ")
		if len(raw) == 0 {
			return errors.New("Missing file identity field")
		}
		for _, c := range raw {
			if !(c >= '0' && c <= '9' || c >= 'A' && c <= 'Z' || c == '-') {
				return errors.New("Unexpected file identity characters")
			}
		}
		*field.dst = string(raw)
	}
	if rep.Hardware != "IAW59FHW303" || !bytes.HasPrefix([]byte(rep.Variant), []byte("59FM")) {
		return errors.New("This receiver models only 59F HW303 files")
	}
	if rep.Part == "55181132" && rep.Software == "18080MZ" && rep.Variant == "59FM3" {
		rep.TargetFields = bytes.Equal(img[0x43f8d:0x43f92], targetRecord[42:47])
	}
	return nil
}

// Process one bounded input. All failure returns discard any accumulated payload.
func reviewDecoder(mode string, input []byte) (*rxOutput, error) {
	res := &rxOutput{}
	rep := &res.Report
	rep.Version = linkTool
	rep.Limits = "Offline only. Assumed record order and file offsets. No verified physical read, CPU addresses, boot coverage or EEPROM. Never flash this output."
	var payload []byte
	switch mode {
	case "demo", "file":
		var expected []byte
		if mode == "demo" {
			if len(input) != 0 {
				return nil, errors.New("Self-test takes no input")
			}
			rep.Source = "Synthetic self-test"
			expected = rxExample()
		} else {
			if len(input) != rxImage {
				return nil, errors.New("Select a 311,296-byte HW303 Decoder BIN or ORI")
			}
			if !bytes.Equal(input[rxGroupSize:rxOffset(1)], make([]byte, rxFill)) {
				return nil, errors.New("The expected 64 KiB gap contains data. Nothing was discarded")
			}
			rep.Source = "Local file replay with synthetic records"
			rep.Attempts = []string{digest(input)}
			expected = append(bytes.Clone(input[:rxGroupSize]), input[rxOffset(1):]...)
		}
		fixture := rxFixture(expected)
		var err error
		payload, err = receiveDecoder(bytes.NewReader(fixture))
		if err != nil || !bytes.Equal(payload, expected) {
			return nil, errors.New("Receiver round trip failed")
		}
		rep.Checks = append(rep.Checks, "Reassembled bytes match the source")
		if mode == "file" && !bytes.Equal(rxProject(payload), input) {
			return nil, errors.New("Reconstructed layout differs from the source")
		}
		for _, test := range []struct {
			offset int
			label  string
		}{
			{rxPrefix, "Bad regular checksum rejected"},
			{rxStream - 1, "Bad final checksum rejected"},
			{-1, "Truncated input rejected"},
		} {
			data := fixture
			if test.offset < 0 {
				data = fixture[:len(fixture)-1]
			} else {
				data[test.offset] ^= 1
			}
			got, err := receiveDecoder(bytes.NewReader(data))
			if test.offset >= 0 {
				data[test.offset] ^= 1
			}
			if err == nil || got != nil {
				return nil, errors.New("Receiver self-test accepted invalid input")
			}
			rep.Checks = append(rep.Checks, test.label)
		}
	case "records", "pair":
		rep.Source = "Unverified data records"
		first := input
		if mode == "pair" {
			if len(input) != 2*rxStream {
				return nil, errors.New("Two data streams of exactly 292,455 bytes each are required")
			}
			first = input[:rxStream]
		}
		var err error
		payload, err = receiveDecoder(bytes.NewReader(first))
		if err != nil {
			return nil, fmt.Errorf("A · %w", err)
		}
		rep.Attempts = []string{digest(first)}
		rep.Checks = append(rep.Checks, "All record lengths and checksums passed")
		if mode == "pair" {
			second := input[rxStream:]
			other, err := receiveDecoder(bytes.NewReader(second))
			if err != nil {
				return nil, fmt.Errorf("B · %w", err)
			}
			for i, v := range payload {
				if other[i] != v {
					return nil, fmt.Errorf("Payloads differ in section %d at byte %d. No export", i/rxGroupSize+1, i%rxGroupSize)
				}
			}
			rep.Attempts = append(rep.Attempts, digest(second))
			rep.Checks = append(rep.Checks, "Both payloads match")
			if bytes.Equal(first, second) {
				rep.Checks = append(rep.Checks, "Identical input streams. Independence cannot be established")
			}
		}
	default:
		return nil, errors.New("Unknown receiver mode")
	}
	img := rxProject(payload)
	if mode != "demo" {
		if err := rxLabel(img, rep); err != nil {
			return nil, err
		}
	}
	rep.FrameCount, rep.DataBytes, rep.FillBytes = rxCount, len(payload), rxFill
	rep.PayloadSHA256, rep.LayoutSHA256 = digest(payload), digest(img)
	for i := 0; i < rxGroups; i++ {
		part := payload[i*rxGroupSize : (i+1)*rxGroupSize]
		rep.Sections = append(rep.Sections, rxSection{i + 1, rxOffset(i), digest(part)})
	}
	if mode == "pair" && rep.TargetFields {
		// Preserve the two received spans individually. Never export invented fill.
		res.First = payload[:rxGroupSize]
		res.Rest = payload[rxGroupSize:]
	}
	return res, nil
}
