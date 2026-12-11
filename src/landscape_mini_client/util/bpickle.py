"""Simple pickler based on landscape.lib.bpickle."""

from typing import Any, Tuple


def dumps(payload: Any) -> bytes:
    if payload is None:
        return b"n"

    if isinstance(payload, bool):
        return f"b{int(payload)}".encode()

    if isinstance(payload, dict):
        return _dumps_dict(payload)

    if isinstance(payload, list):
        return _dumps_list(payload)

    if isinstance(payload, tuple):
        return _dumps_tuple(payload)

    if isinstance(payload, str):
        encoded = payload.encode("utf-8")
        return f"u{len(encoded)}:".encode() + encoded

    if isinstance(payload, bytes):
        return f"s{len(payload)}:".encode() + payload

    if isinstance(payload, int):
        return f"i{payload};".encode()

    if isinstance(payload, float):
        return f"f{payload!r};".encode()

    raise ValueError(f"Unsupported type: {type(payload).__name__}")


def _dumps_dict(payload: dict) -> bytes:
    pickled = [b"d"]

    for key, value in payload.items():
        pickled.append(dumps(key))
        pickled.append(dumps(value))

    pickled.append(b";")
    return b"".join(pickled)


def _dumps_list(payload: list) -> bytes:
    return b"l" + b"".join(dumps(value) for value in payload) + b";"


def _dumps_tuple(payload: tuple) -> bytes:
    return b"t" + b"".join(dumps(value) for value in payload) + b";"


def loads(payload: bytes) -> Tuple[Any, int]:
    typecode = chr(payload[0])

    if typecode == "d":
        return loads_dict(payload)

    if typecode == "l":
        return loads_list(payload)

    if typecode == "t":
        return loads_tuple(payload)

    if typecode == "u":
        length, rest = payload[1:].split(b":", maxsplit=1)
        length = int(length)
        string = rest[:length].decode("utf-8")
        return string, length + len(f"u{length}:")

    if typecode == "s":
        length, rest = payload[1:].split(b":", maxsplit=1)
        length = int(length)
        bytestring = rest[:length]
        return bytestring, length + len(f"s{length}:")

    if typecode == "b":
        return bool(int(payload[1:2])), 2

    if typecode == "i":
        length = payload.find(b";", 1)
        number = int(payload[1:length])
        return number, length + 1

    if typecode == "f":
        length = payload.find(b";", 1)
        number = float(payload[1:length])
        return number, length + 1

    if typecode == "n":
        return None, 1

    raise ValueError(f"Unknown type character: {typecode}")


def loads_dict(payload: bytes) -> Tuple[dict, int]:
    index = 1
    result = {}

    while chr(payload[index]) != ";":
        key, inc = loads(payload[index:])
        index += inc
        value, inc = loads(payload[index:])
        index += inc

        result[key] = value

    return result, index + 1


def loads_list(payload: bytes) -> Tuple[list, int]:
    index = 1
    result = []

    while chr(payload[index]) != ";":
        value, inc = loads(payload[index:])
        index += inc
        result.append(value)

    return result, index + 1


def loads_tuple(payload: bytes) -> Tuple[tuple, int]:
    index = 1
    result = []

    while chr(payload[index]) != ";":
        value, inc = loads(payload[index:])
        index += inc
        result.append(value)

    return tuple(result), index + 1
