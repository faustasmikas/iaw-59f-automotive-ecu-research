package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"runtime"
	"slices"
	"strings"
	"time"
)

type adapter struct {
	list  func() []Device
	open  func(string) (line, error)
	pause func(time.Duration)
}

func (a adapter) run(in *bufio.Scanner, out io.Writer) *linkReport {
	r := newLink(a.list())
	fmt.Fprintf(out, "\n  %s  |  Connection test\n  %s\n\n", linkTool, targetLabel)
	if len(r.Ports) == 0 {
		r.Result = "No FTDI 0403:6001 serial port. Check USB and the serial driver."
		return r
	}
	fmt.Fprintln(out, "  FTDI 0403:6001 ports    "+strings.Join(r.Ports, "   "))
	fmt.Fprintln(out, "  K-Line                  10400 baud / 8N1")
	fmt.Fprintln(out, "\n  Identification only. No fault clearing, memory access or ECU writes.")
	fmt.Fprintln(out, "  Use one isolated bench ECU. Check fused power, grounds and K-Line.")
	fmt.Fprintln(out, "  Disconnect actuators. Close Lab and all other diagnostic programs.")
	fmt.Fprintln(out, "  Confirm the correct KKL port. A USB ID alone is insufficient.")
	fmt.Fprint(out, "\n  Type the KKL port (e.g. "+r.Ports[0]+") to confirm, or Enter to cancel > ")
	if !in.Scan() {
		return nil
	}
	choice := strings.TrimSpace(in.Text())
	if runtime.GOOS == "windows" {
		choice = strings.ToUpper(choice)
	}
	if choice == "" {
		return nil
	}
	if !validPort.MatchString(choice) || !slices.Contains(r.Ports, choice) {
		fmt.Fprintln(out, "  That port is not in the list.")
		return nil
	}
	r.run(choice, a.list(), a.open, a.pause)
	return r
}

// Exclusive creation keeps an earlier result intact, even after a second run.
func saveLink(folder string, r *linkReport) (string, error) {
	data, err := json.MarshalIndent(r, "", "  ")
	if err != nil {
		return "", err
	}
	data = append(data, '\n')
	for i := 1; i <= 999; i++ {
		name := fmt.Sprintf("59F-KKL-test-%03d.json", i)
		f, e := os.OpenFile(filepath.Join(folder, name), os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
		if os.IsExist(e) {
			continue
		}
		if e != nil {
			return "", e
		}
		_, e = f.Write(data)
		end := f.Close()
		if e != nil {
			return "", e
		}
		if end != nil {
			return "", end
		}
		return name, nil
	}
	return "", os.ErrExist
}

func checkConsole(in io.Reader, out io.Writer, folder string, a adapter) int {
	input := bufio.NewScanner(in)
	defer func() { fmt.Fprint(out, "\n  Press Enter to close. "); input.Scan() }()
	r := a.run(input, out)
	if r == nil {
		fmt.Fprintln(out, "\n  Cancelled. No serial port was opened.")
		return 2
	}
	for _, s := range r.Exchanges {
		fmt.Fprintf(out, "  %-20s  %4d ms    %s\n", s.Action, s.ElapsedMs, s.Outcome)
	}
	fmt.Fprintf(out, "\n  %s  |  %s\n  %s\n", r.Status, r.Stage, r.Result)
	if r.OSCode != 0 {
		fmt.Fprintf(out, "  System error %d\n", r.OSCode)
	}
	fmt.Fprintln(out, "  This checks diagnostic communication only.")
	if name, err := saveLink(folder, r); err == nil {
		fmt.Fprintln(out, "\n  Attach this report from the same folder as the program:")
		fmt.Fprintln(out, "  "+name)
	} else {
		fmt.Fprintln(out, "\n  Cannot save beside the program. Copy the following report instead.")
		enc := json.NewEncoder(out)
		enc.SetIndent("  ", "  ")
		enc.Encode(r)
		return 3
	}
	if r.Status == "PASS" {
		return 0
	}
	return 1
}
