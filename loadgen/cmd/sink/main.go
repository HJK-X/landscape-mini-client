// Counting HTTP sink for loadgen benchmarks. Reads each request fully,
// counts it, writes a minimal bpickle response, and prints the received
// rate every 2 seconds.
package main

import (
	"bufio"
	"flag"
	"fmt"
	"io"
	"net"
	"strconv"
	"strings"
	"sync/atomic"
	"time"
)

var ports = flag.String("ports", "18923,18924,18925,18926", "comma-separated listen ports")

// bpickle of {"next-expected-sequence": 2, "next-exchange-token": "t"}.
var responseBody = []byte("du22:next-expected-sequencei2;u19:next-exchange-tokenu1:t;")

var response = "HTTP/1.1 200 OK\r\n" +
	"Content-Type: application/octet-stream\r\n" +
	"Content-Length: " + strconv.Itoa(len(responseBody)) + "\r\n" +
	"Connection: close\r\n\r\n" +
	string(responseBody)

var received atomic.Uint64

func handle(conn net.Conn) {
	defer conn.Close()
	conn.SetDeadline(time.Now().Add(30 * time.Second))
	reader := bufio.NewReader(conn)

	contentLength := 0
	for {
		line, err := reader.ReadString('\n')
		if err != nil {
			return
		}
		if strings.HasPrefix(strings.ToLower(line), "content-length:") {
			contentLength, _ = strconv.Atoi(strings.TrimSpace(line[15:]))
		}
		if line == "\r\n" {
			break
		}
	}
	if _, err := io.CopyN(io.Discard, reader, int64(contentLength)); err != nil {
		return
	}
	received.Add(1)
	conn.Write([]byte(response)) // ignore error: client may not read
}

func listen(port string) {
	ln, err := net.Listen("tcp", "0.0.0.0:"+port)
	if err != nil {
		fmt.Println(err)
		return
	}
	for {
		conn, err := ln.Accept()
		if err != nil {
			continue
		}
		go handle(conn)
	}
}

func main() {
	flag.Parse()
	for _, p := range strings.Split(*ports, ",") {
		go listen(p)
	}
	fmt.Printf("counting sink on ports %s\n", *ports)

	last := uint64(0)
	for {
		time.Sleep(2 * time.Second)
		now := received.Load()
		fmt.Printf("SINK received: %d total, %d/s\n", now, (now-last)/2)
		last = now
	}
}
