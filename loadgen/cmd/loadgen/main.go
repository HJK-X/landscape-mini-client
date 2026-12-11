// Fire-and-forget Landscape message load generator.
//
// Reads a landscape-mini-client JSON message template (with {"$tuple": [...]}
// support), bpickle-encodes it, and POSTs it to a message-system endpoint as
// fast as possible without reading responses.
package main

import (
	"bytes"
	"encoding/json"
	"flag"
	"fmt"
	"net"
	"os"
	"sort"
	"strconv"
	"strings"
	"sync/atomic"
	"time"
)

var (
	host     = flag.String("host", "10.227.59.86", "target host")
	ports    = flag.String("ports", "18923,18924,18925,18926", "comma-separated target ports")
	message  = flag.String("message", "", "JSON template file to send (required)")
	workers  = flag.Int("workers", 1, "concurrent send workers")
	duration = flag.Duration("duration", 6*time.Second, "how long to run")
	dump     = flag.String("dump", "", "write the bpickle-encoded request body to this file and exit")
)

// encodeBpickle writes v in landscape's bpickle wire format.
func encodeBpickle(buf *bytes.Buffer, v any) {
	switch t := v.(type) {
	case nil:
		buf.WriteByte('n')
	case bool:
		if t {
			buf.WriteString("b1")
		} else {
			buf.WriteString("b0")
		}
	case json.Number:
		s := t.String()
		if strings.ContainsAny(s, ".eE") {
			f, _ := t.Float64()
			buf.WriteString("f" + strconv.FormatFloat(f, 'g', -1, 64) + ";")
		} else {
			buf.WriteString("i" + s + ";")
		}
	case string:
		buf.WriteString("u" + strconv.Itoa(len(t)) + ":" + t)
	case []any:
		buf.WriteByte('l')
		for _, item := range t {
			encodeBpickle(buf, item)
		}
		buf.WriteByte(';')
	case map[string]any:
		if raw, ok := t["$tuple"]; ok && len(t) == 1 {
			buf.WriteByte('t')
			for _, item := range raw.([]any) {
				encodeBpickle(buf, item)
			}
			buf.WriteByte(';')
			return
		}
		keys := make([]string, 0, len(t))
		for k := range t {
			keys = append(keys, k)
		}
		sort.Strings(keys) // match landscape.lib.bpickle dict ordering
		buf.WriteByte('d')
		for _, k := range keys {
			encodeBpickle(buf, k)
			encodeBpickle(buf, t[k])
		}
		buf.WriteByte(';')
	default:
		panic(fmt.Sprintf("unsupported type %T", v))
	}
}

func buildRequest(host string, port string, body []byte) []byte {
	var b bytes.Buffer
	fmt.Fprintf(&b, "POST /message-system HTTP/1.1\r\n")
	fmt.Fprintf(&b, "Host: %s:%s\r\n", host, port)
	fmt.Fprintf(&b, "User-Agent: lmc-loadgen/0.1\r\n")
	fmt.Fprintf(&b, "X-Message-Api: 3.3\r\n")
	fmt.Fprintf(&b, "X-Computer-ID: loadgen\r\n")
	fmt.Fprintf(&b, "Content-Type: application/octet-stream\r\n")
	fmt.Fprintf(&b, "Content-Length: %d\r\n", len(body))
	fmt.Fprintf(&b, "Connection: close\r\n\r\n")
	b.Write(body)
	return b.Bytes()
}

func main() {
	flag.Parse()
	if *message == "" {
		fmt.Fprintln(os.Stderr, "-message is required")
		os.Exit(1)
	}

	raw, err := os.ReadFile(*message)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	dec := json.NewDecoder(bytes.NewReader(raw))
	dec.UseNumber()
	var msg any
	if err := dec.Decode(&msg); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}

	obj, ok := msg.(map[string]any)
	if !ok {
		fmt.Fprintln(os.Stderr, "message file must contain a message object")
		os.Exit(1)
	}
	if _, hasMessages := obj["messages"]; !hasMessages {
		obj = map[string]any{"messages": []any{obj}}
	}
	obj["server-uuid"] = "loadgen"
	obj["sequence"] = json.Number("2")
	obj["next-expected-sequence"] = json.Number("2")

	var body bytes.Buffer
	encodeBpickle(&body, obj)
	fmt.Printf("wire size: %d bytes\n", body.Len())

	if *dump != "" {
		if err := os.WriteFile(*dump, body.Bytes(), 0o644); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		return
	}

	portList := strings.Split(*ports, ",")
	requests := make(map[string][]byte, len(portList))
	for _, p := range portList {
		requests[p] = buildRequest(*host, p, body.Bytes())
	}

	var sent atomic.Uint64
	var errs atomic.Uint64
	deadline := time.Now().Add(*duration)

	for w := 0; w < *workers; w++ {
		go func(w int) {
			i := w
			for time.Now().Before(deadline) {
				port := portList[i%len(portList)]
				conn, err := net.DialTimeout("tcp", *host+":"+port, 2*time.Second)
				if err == nil {
					conn.SetDeadline(time.Now().Add(5 * time.Second))
					_, err = conn.Write(requests[port])
					conn.Close()
				}
				if err != nil {
					errs.Add(1)
				} else {
					sent.Add(1)
				}
				i++
			}
		}(w)
	}

	start := time.Now()
	last := uint64(0)
	for time.Since(start) < *duration+500*time.Millisecond {
		time.Sleep(2 * time.Second)
		now := sent.Load()
		fmt.Printf("sent: %d total, %s/s (%d errors)\n",
			now, comma(now-last), errs.Load())
		last = now
	}
}

func comma(n uint64) string {
	s := strconv.FormatUint(n/2, 10) // per-second rate over a 2s window
	out := make([]byte, 0, len(s)+len(s)/3)
	for i, c := range s {
		if i > 0 && (len(s)-i)%3 == 0 {
			out = append(out, ',')
		}
		out = append(out, byte(c))
	}
	return string(out)
}
