import json
from argparse import Namespace
from unittest.mock import patch

from ..send_message import send_prepared_message


def make_args(message_path):
    return Namespace(
        message=str(message_path),
        protocol="http",
        verify=False,
        timeout=5,
    )


def make_storage():
    return {
        "registered": True,
        "registration_info": {
            "server_host": "localhost",
            "server_port": ":8080",
            "server_uuid": "server-uuid",
            "secure_id": "secure-id",
        },
    }


def test_send_single_message(tmp_path):
    message_path = tmp_path / "message.json"
    message_path.write_text(
        json.dumps({"type": "text-message", "message": "Hello"}),
    )
    storage = make_storage()

    with patch(
        "landscape_mini_client.commands.send_message.send_message",
        return_value=(
            200,
            {"next-expected-sequence": 3, "next-exchange-token": "token"},
        ),
    ) as send_message_mock:
        send_prepared_message(make_args(message_path), storage)

    sent_message = send_message_mock.call_args.args[1]
    assert sent_message["messages"] == [
        {"type": "text-message", "message": "Hello"},
    ]
    assert sent_message["server-uuid"] == "server-uuid"
    assert sent_message["sequence"] == 2
    assert sent_message["next-expected-sequence"] == 2


def test_send_message_decodes_tuples(tmp_path):
    message_path = tmp_path / "message.json"
    message_path.write_text(
        json.dumps(
            {
                "type": "load-average",
                "load-averages": [{"$tuple": [1739918100, 0.25]}],
            },
        ),
    )
    storage = make_storage()

    with patch(
        "landscape_mini_client.commands.send_message.send_message",
        return_value=(
            200,
            {"next-expected-sequence": 3, "next-exchange-token": "token"},
        ),
    ) as send_message_mock:
        send_prepared_message(make_args(message_path), storage)

    sent_message = send_message_mock.call_args.args[1]
    assert sent_message["messages"][0]["load-averages"] == [
        (1739918100, 0.25),
    ]
