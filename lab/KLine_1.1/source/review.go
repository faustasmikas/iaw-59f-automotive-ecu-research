package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
)

// Offline analysis of a saved stream only. No transport operations or session
// reconstruction. No reference data bytes are used to construct the image.
const spareSHA = "ad68c91d457697eb28afed0b93ad3a13a827a35f4dae95cc48202dbfd5857aa6"
const rawLimit = 4 << 20

type reviewResult struct {
	Matches int
	Records int
	Groups  int
	Payload int
	Digest  string
	Detail  string
	Image   []byte `json:",omitempty"`
}

func review(b []byte) reviewResult {
	// No clock available in a raw file. Only framing, order and content are checked.
	var id recognizer
	id.accept(0, b)
	out := reviewResult{Matches: id.Matches}
	data := make([]byte, 0, 256<<10)
	header := []byte{0x80, 1, 0x10}
	for len(b) > 0 {
		i := bytes.Index(b, header)
		if i < 0 {
			break
		}
		b = b[i:]
		if len(b) < 10 {
			break
		}
		// Only the two observed data response lengths qualify. Ignore unrelated traffic.
		if b[4] != 0x76 || b[5] != 0x21 || (b[3] != 54 && b[3] != 22) {
			b = b[1:]
			continue
		}
		pos := out.Records % 342
		size := 48
		if pos == 341 {
			size = 16
		}
		if out.Groups >= 16 || len(b) < size+11 || int(b[3]) != size+6 || int(b[9]) != size ||
			int(b[6]) != 0x40+(pos*48)/256 || b[7] != 0 || b[8] != 0 {
			out.Detail = "Unexpected response layout or incomplete record. No image exported."
			return out
		}
		var sum byte
		for _, v := range b[:10+size] {
			sum += v
		}
		if sum != b[10+size] {
			out.Detail = "A data response failed its checksum. No image exported."
			return out
		}
		data = append(data, b[10:10+size]...)
		out.Records++
		out.Payload = len(data)
		if size == 16 {
			out.Groups++
		}
		b = b[11+size:]
	}
	if out.Records == 0 {
		out.Detail = "No recognized flash data. A model check alone contains no flash image."
		return out
	}
	if out.Groups != 16 || len(data) != 256<<10 {
		out.Detail = "Incomplete flash data. No image exported."
		return out
	}
	// Recreate the 320 KiB file layout. The gap is display padding, never RX credit.
	image := make([]byte, 320<<10)
	copy(image, data[:0x8000])
	for i := 0x8000; i < 0x18000; i++ {
		image[i] = 0xff
	}
	copy(image[0x18000:], data[0x8000:])
	out.Digest = fmt.Sprintf("%x", sha256.Sum256(image))
	if out.Digest != spareSHA {
		out.Detail = "Complete layout but different from the known 1808 spare. No image exported."
		return out
	}
	out.Image = image
	out.Detail = "Exact spare file match. The BIN contains 256 KiB from the trace plus 64 KiB of FF padding."
	return out
}

func reviewHTTP(w http.ResponseWriter, r *http.Request) {
	if r.ContentLength <= 0 || r.ContentLength > rawLimit {
		http.Error(w, "Select a nonempty stream.raw up to 4 MiB.", 400)
		return
	}
	b, err := io.ReadAll(http.MaxBytesReader(w, r.Body, rawLimit))
	if err != nil || int64(len(b)) != r.ContentLength {
		http.Error(w, "Incomplete local file", 400)
		return
	}
	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(review(b))
}
