# Landscape Mini Client

This is a mini-fied version of the Landscape Client. Minimally
compatible with minimal dependencies.

Intended to be used for testing.

Setup

    python3 -m venv ./venv
    . ./venv/bin/activate
    pip install -r ./requirements.txt

Register your client with a Landscape Server instance:

    python -m src.landscape_mini_client register \
        --account-name=standalone \
        --computer-title=mini-client \
        --server-host=localhost \
        --port=8080

Most calls default to HTTPS. If it hangs because of this, try with `--protocol=http --no-verify`.

Send a JSON-file as a message (after registration is accepted):

    python -m src.landscape_mini_client send_message --message=./my-message.json

The file can contain one message object or a complete payload with a `messages`
list. The `message_templates` directory contains an example for every
client-to-server message type supported by Landscape's message schemas:

    python -m src.landscape_mini_client send_message \
        --message=./message_templates/network-activity.json

`message_templates/legacy/` contains types removed from current clients but
accepted by older servers (`computer-uptime`, `client-uptime`,
`hardware-inventory`, `change-ha-service`), for simulating old clients. Old
clients used the same wire format: bpickle body, `X-Message-Api: 3.3` header,
and the `/message-system` endpoint are unchanged since at least 16.03.

Edit the example values and timestamp before sending. Landscape requires tuples
for some fields, but JSON only has arrays. Use `{"$tuple": [value1, value2]}`
for those fields, as shown in the templates. Ordinary JSON arrays remain lists.

Generate a random message that looks like real client data, instead of editing
a template by hand:

    python -m src.landscape_mini_client generate_message \
        --type=packages --count=500 --output=./packages-500.json
    python -m src.landscape_mini_client send_message --message=./packages-500.json

`--count` controls the number of items or data points where the message type
has a natural cardinality, `--seed` makes the output reproducible. Run
`generate_message --help` for the list of supported types.

For high-volume load generation the `loadgen` directory contains a Go
fire-and-forget sender (with a matching counting sink) that reuses these JSON
templates; see `loadgen/README.md`. Never run it against a production
Landscape Server.
