import pytest

from ..util import bpickle


@pytest.mark.parametrize(
    "value",
    [
        None,
        True,
        False,
        42,
        2.5,
        "hello",
        "À",
        b"bytes",
        [1, 2.5, False, None],
        (1, "two", 3.0),
        {"string": "value", "integer": 1, "float": 2.5, "flag": True},
    ],
)
def test_round_trip(value):
    assert bpickle.loads(bpickle.dumps(value))[0] == value
