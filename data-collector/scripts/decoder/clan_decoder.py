#!/usr/bin/env python3
"""
clan_decoder.py

Decode a captured clan response (.data) into clan_roster.json.

Usage (from the data-collector folder):
    python clan_decoder.py clan_response.data
    python clan_decoder.py clan_response.data --output clan_roster.json

This reads a response capture only; it does not send or modify requests.
Known roster mappings:
    Player   = player record field 2 (UTF-8)
    PlayerID = player record field 1
    ATK      = player record field 9
    Role     = player record field 7:
                 4 Member, 3 Glory Member, 2 Vice Leader, 1 Leader
"""
import argparse
import json
import struct
from pathlib import Path


def read_varint(data, offset):
    value = 0
    shift = 0
    while offset < len(data):
        byte = data[offset]
        offset += 1
        value |= (byte & 0x7F) << shift
        if byte < 0x80:
            return value, offset
        shift += 7
        if shift >= 70:
            raise ValueError("Invalid protobuf varint (too long)")
    raise ValueError("Unexpected end of data while reading varint")


def parse_message(data):
    """Return protobuf fields as (field_number, wire_type, value) tuples."""
    fields = []
    offset = 0

    while offset < len(data):
        key, offset = read_varint(data, offset)
        number, wire = key >> 3, key & 7
        if number == 0:
            raise ValueError("Invalid protobuf field number 0")

        if wire == 0:
            value, offset = read_varint(data, offset)
        elif wire == 1:
            if offset + 8 > len(data):
                raise ValueError("Truncated fixed64 field")
            value = data[offset:offset + 8]
            offset += 8
        elif wire == 2:
            size, offset = read_varint(data, offset)
            end = offset + size
            if end > len(data):
                raise ValueError("Length-delimited field exceeds message")
            value = data[offset:end]
            offset = end
        elif wire == 5:
            if offset + 4 > len(data):
                raise ValueError("Truncated fixed32 field")
            value = data[offset:offset + 4]
            offset += 4
        else:
            raise ValueError(f"Unsupported protobuf wire type {wire}")

        fields.append((number, wire, value))

    return fields


def first(fields, number, default=None):
    return next((value for field, _wire, value in fields if field == number), default)


def all_values(fields, number):
    return [value for field, _wire, value in fields if field == number]


def decode_text(value):
    if not isinstance(value, bytes):
        return value
    return value.decode("utf-8", errors="replace")


ROLE_NAMES = {
    4: "Member",
    3: "Glory Member",
    2: "Vice Leader",
    1: "Leader",
}


def decode_response(path):
    raw = Path(path).read_bytes()
    if len(raw) < 6:
        raise ValueError("Capture is shorter than the 6-byte frame header")

    counter = struct.unpack("<H", raw[:2])[0]
    declared_length = struct.unpack("<I", raw[2:6])[0]
    payload = raw[6:]

    if declared_length != len(payload):
        raise ValueError(
            f"Frame length mismatch: header says {declared_length}, "
            f"file contains {len(payload)} payload bytes"
        )

    outer = parse_message(payload)
    # In this capture, outer field 2 contains the clan response message.
    clan_blob = first(outer, 2)
    if not isinstance(clan_blob, bytes):
        raise ValueError("Could not find clan message in outer field 2")

    clan_fields = parse_message(clan_blob)
    metadata_blob = first(clan_fields, 1)
    if not isinstance(metadata_blob, bytes):
        raise ValueError("Could not find clan metadata in clan field 1")
    metadata = parse_message(metadata_blob)

    roster = []
    for player_blob in all_values(clan_fields, 2):
        if not isinstance(player_blob, bytes):
            continue
        player_fields = parse_message(player_blob)

        player_id = first(player_fields, 1)
        player_name = first(player_fields, 2)
        if player_id is None or player_name is None:
            continue

        role_code = first(player_fields, 7)
        roster.append({
            "Player": decode_text(player_name),
            "PlayerID": player_id,
            "ATK": first(player_fields, 9),
            "Role": ROLE_NAMES.get(role_code, f"Unknown ({role_code})"),
            "RoleCode": role_code,
        })

    clan_name = decode_text(first(metadata, 2, b""))
    return {
        "message_counter": counter,
        "clan": {
            "name": clan_name,
            "player_count": len(roster),
        },
        "players": roster,
    }


def main():
    parser = argparse.ArgumentParser(description="Decode a captured clan response.")

    default_response = (
        Path(__file__).resolve().parents[1]
        / "responses"
        / "clan_response.data"
    )
    parser.add_argument("response", nargs="?", default=str(default_response))

    parser.add_argument("--output", default="clan_roster.json")
    args = parser.parse_args()

    result = decode_response(args.response)
    output_path = Path(args.output)
    output_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Decoded {len(result['players'])} players from {result['clan']['name']}.")
    print(f"JSON written to: {output_path.resolve()}")


if __name__ == "__main__":
    main()
