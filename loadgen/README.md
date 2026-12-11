# loadgen

Go fire-and-forget Landscape message load generator, for when the Python
mini client is the throughput bottleneck.

`loadgen` reads a JSON message template produced by the mini client's
`generate_message` command, bpickle-encodes it (including the
`{"$tuple": [...]}` extension), wraps it in the exchange envelope, and POSTs
it to a message-system endpoint with concurrent workers, without reading
responses. `sink` is a matching counting HTTP sink for the receiving end,
so delivered rate stays measurable.

Build:

    cd loadgen
    go build ./cmd/loadgen
    go build ./cmd/sink

Run:

    # on the receiving side (any host, never a production Landscape Server)
    ./sink

    # on the sending side
    python -m src.landscape_mini_client generate_message \
        --type=packages --count=500 -o /tmp/msg.json   # from the repo root
    ./loadgen -host <sink-ip> -message /tmp/msg.json -workers 64 -duration 6s

`loadgen` flags: `-host`, `-ports` (comma-separated, default
18923,18924,18925,18926), `-workers`, `-duration`, and `-dump <file>` to
write the bpickle-encoded body and exit (for wire-format verification).

The encoder sorts dict keys exactly like `landscape.lib.bpickle`; the Python
mini client preserves insertion order. Both are valid on the wire (the
server's `loads_dict` reads key/value pairs sequentially).

## Benchmark results (2026-12-11)

16-core dev container sending over the LXD bridge to a second container
running `sink`; 6-second runs, fire-and-forget, zero errors. Small payload
is load-average (183 B wire), large is packages with 500 ids (8.6 KB wire).

| Payload | 1 worker | 16 workers | 64 workers |
| --- | --- | --- | --- |
| small | ~23,800/s | ~29,700/s | ~59,400/s |
| large | ~20,800/s | ~47,200/s | ~60,100/s |

Sink-side received total matched the sum of client-side sent counts exactly
(1,445,882 across all runs). The Python mini client tops out around 2k/s
sequential (it opens a new TCP connection per message and reads every
response); raw-socket Python fire-and-forget reaches ~20k/s on one worker
but degrades with more workers.
