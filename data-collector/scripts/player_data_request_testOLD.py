#!/usr/bin/env python3
"""
player_data_request_test.py

Build a player-profile request packet from a captured request template.

This is a packet builder only: it does not send anything to the game server.
It preserves the captured request's inner authentication/encrypted fields and
replaces the outer protobuf field 2 (the target player ID).

Usage:
    python player_data_request_test.py --template adeebja_request.data --player-id 63623852
    python player_data_request_test.py --template adeebja_request.data --player-id 63623852 --output profile_request.data

Important:
The captured template contains account/session-related data. Keep it private.
The observed captures support that outer field 2 is the target player ID, but
the server may require a fresh or otherwise valid inner payload. Verify with a
new capture before attempting any network replay.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import struct


def read_varint(data: bytes, offset: int) -> tuple[int, int]:
    value = 0
    shift = 0
    while offset < len(data):
        byte = data[offset]
        offset += 1
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return value, offset
        shift += 7
        if shift >= 70:
            raise ValueError("Malformed protobuf varint.")
    raise ValueError("Truncated protobuf varint.")


def encode_varint(value: int) -> bytes:
    if value < 0:
        raise ValueError("Protobuf varints must be non-negative.")
    out = bytearray()
    while value > 0x7F:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    out.append(value)
    return bytes(out)


def replace_outer_player_id(payload: bytes, player_id: int) -> bytes:
    """Replace field 2 (wire type 0) while preserving all other raw fields."""
    out = bytearray()
    offset = 0
    found = False

    while offset < len(payload):
        field_start = offset
        key, offset = read_varint(payload, offset)
        field_number, wire_type = key >> 3, key & 0x07

        if field_number == 0:
            raise ValueError("Invalid protobuf field number 0.")

        if wire_type == 0:
            value, offset = read_varint(payload, offset)
            if field_number == 2:
                if found:
                    raise ValueError("Request has multiple outer field-2 values.")
                out.extend(payload[field_start:field_start])  # no-op; documents raw-field boundary
                out.extend(encode_varint(key))
                out.extend(encode_varint(player_id))
                found = True
            else:
                out.extend(payload[field_start:offset])

        elif wire_type == 1:
            end = offset + 8
            if end > len(payload):
                raise ValueError("Truncated fixed64 field.")
            out.extend(payload[field_start:end])
            offset = end

        elif wire_type == 2:
            length, offset = read_varint(payload, offset)
            end = offset + length
            if end > len(payload):
                raise ValueError("Truncated length-delimited field.")
            out.extend(payload[field_start:end])
            offset = end

        elif wire_type == 5:
            end = offset + 4
            if end > len(payload):
                raise ValueError("Truncated fixed32 field.")
            out.extend(payload[field_start:end])
            offset = end

        else:
            raise ValueError(f"Unsupported protobuf wire type {wire_type}.")

    if not found:
        raise ValueError("Template does not contain outer field 2 (player ID).")

    return bytes(out)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a player-profile request packet from a captured template.")
    parser.add_argument("--template", required=True, help="Captured player request .data file")
    parser.add_argument("--player-id", required=True, type=int, help="Numeric target player ID")
    parser.add_argument("--output", default="player_data_request.data", help="Output packet filename")
    args = parser.parse_args()

    if args.player_id <= 0:
        parser.error("--player-id must be a positive integer")

    template_path = Path(args.template)
    if not template_path.is_file():
        raise FileNotFoundError(f"Template not found: {template_path}")

    captured = template_path.read_bytes()
    if len(captured) < 6:
        raise ValueError("Template is shorter than the 6-byte frame header.")

    message_counter = struct.unpack("<H", captured[:2])[0]
    declared_length = struct.unpack("<I", captured[2:6])[0]
    payload = captured[6:]

    if declared_length != len(payload):
        raise ValueError(
            f"Template frame length mismatch: header says {declared_length}, "
            f"file contains {len(payload)} payload bytes."
        )

    rebuilt_payload = replace_outer_player_id(payload, args.player_id)
    packet = struct.pack("<HI", message_counter, len(rebuilt_payload)) + rebuilt_payload

    output_path = Path(args.output)
    output_path.write_bytes(packet)

    print("Request packet built (not sent).")
    print(f"Template:        {template_path.name}")
    print(f"Message counter: {message_counter} (0x{message_counter:04x})")
    print(f"Target player ID: {args.player_id}")
    print(f"Packet size:     {len(packet)} bytes")
    print(f"Saved to:        {output_path}")


if __name__ == "__main__":
    main()
