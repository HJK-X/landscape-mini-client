import json

import pytest

from ..commands.send_message import decode_json_value
from ..generate import (
    DEFAULT_COUNTS,
    GENERATORS,
    encode_json_value,
    generate_message,
)
from ..util import bpickle


@pytest.mark.parametrize("message_type", sorted(GENERATORS))
def test_generated_message_is_valid(message_type):
    message = generate_message(message_type, seed=42)

    assert message["type"] == message_type
    assert message["api"] == "3.3"
    assert isinstance(message["timestamp"], int)
    assert bpickle.loads(bpickle.dumps(message))[0] == message


@pytest.mark.parametrize("message_type", sorted(GENERATORS))
def test_generated_message_survives_template_round_trip(message_type):
    """encode -> json -> decode must reproduce the generated message."""
    message = generate_message(message_type, seed=7)
    template_json = json.dumps(encode_json_value(message))

    assert decode_json_value(json.loads(template_json)) == message


def test_packages_honors_count():
    message = generate_message("packages", count=500, seed=1)

    # Ranges count as one list entry but cover several ids; expand to check.
    ids = []
    for entry in message["installed"]:
        if isinstance(entry, tuple):
            ids.extend(range(entry[0], entry[1] + 1))
        else:
            ids.append(entry)
    assert len(ids) == 500
    assert all(isinstance(entry, (int, tuple)) for entry in message["installed"])


def test_packages_contains_collapsed_ranges():
    message = generate_message("packages", count=500, seed=1)
    ranges = [entry for entry in message["installed"] if isinstance(entry, tuple)]

    assert ranges
    for start, end in ranges:
        assert end > start


def test_add_packages_honors_count():
    message = generate_message("add-packages", count=500, seed=1)

    assert len(message["packages"]) == 500
    names = [package["name"] for package in message["packages"]]
    assert len(set(names)) == len(names)


def test_add_packages_beyond_pool_uses_synthetic_names():
    from ..package_names import PACKAGE_NAMES

    message = generate_message("add-packages", count=len(PACKAGE_NAMES) + 10, seed=1)
    names = [package["name"] for package in message["packages"]]
    assert len(set(names)) == len(names)


def test_count_defaults_are_defined_for_countable_types():
    for message_type, default in DEFAULT_COUNTS.items():
        assert default >= 1, message_type


def test_series_messages_space_points_by_step():
    from ..generate import STEP_SECONDS

    message = generate_message("load-average", count=5, now=1_800_000_000, seed=1)
    timestamps = [point[0] for point in message["load-averages"]]

    assert len(timestamps) == 5
    assert timestamps[-1] == 1_800_000_000
    assert all(b - a == STEP_SECONDS for a, b in zip(timestamps, timestamps[1:]))


def test_seed_makes_generation_reproducible():
    assert generate_message("snaps", count=5, seed=99) == generate_message(
        "snaps", count=5, seed=99
    )


def test_unknown_type_lists_supported_types():
    with pytest.raises(ValueError, match="No random generator") as excinfo:
        generate_message("keystone-token")

    assert "packages" in str(excinfo.value)
