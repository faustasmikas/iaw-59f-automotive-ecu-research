package main

// USB-only check. Never transmits bytes, issues a break or changes FTDI EEPROM.
import (
	"errors"
	"io"
	"slices"
)

type rateStep struct {
	Requested, Reported uint32
	Result              string
}
type rateReport struct {
	Tool, Test, Status, Result string
	Steps                      []rateStep
}
type driverSettings interface {
	checkRate(uint32) (uint32, error)
	restore() error
	io.Closer
}

func checkDriver(port string, devices []Device, open func(string) (driverSettings, error)) rateReport {
	r := rateReport{Tool: linkTool, Test: "USB only · no ECU or wire speed measurement", Status: "STOPPED"}
	if !slices.Contains(cablePorts(devices), port) {
		r.Result = "Select a currently connected FTDI 0403:6001 COM port"
		return r
	}
	s, err := open(port)
	if err != nil {
		r.Result = "Cannot open the adapter or read its settings. Close other serial tools and check the driver."
		return r
	}
	r.Status = "PASS"
	r.Result = "Both requested rates reported. This does not test physical line speed or flash access."
	for _, rate := range []uint32{10400, 62000} {
		actual, err := s.checkRate(rate)
		step := rateStep{rate, actual, "Matched"}
		if err != nil {
			step.Result = "Driver setting failed"
		} else if actual != rate {
			step.Result = "Different rate reported"
		}
		r.Steps = append(r.Steps, step)
		if err != nil || actual != rate {
			r.Status = "CHECK"
			r.Result = "The driver did not report the requested setting. This does not establish an ECU problem."
			break
		}
	}
	if errors.Join(s.restore(), s.Close()) != nil {
		r.Status = "STOPPED"
		r.Result = "Could not restore or close the adapter. Reconnect USB before further use."
	}
	return r
}
