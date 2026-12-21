#!/usr/bin/env python3
"""Export ``PALETTE`` and ``FRAMES`` from a Python module as an Aseprite file.

The source module must define ``PALETTE`` as ``character -> #rrggbb`` and
``FRAMES`` as equally sized arrays of strings. A dot is a transparent pixel.
Only Python's standard library is used, so the GitHub workflow does not need
an Aseprite installation.
"""

from __future__ import annotations

import argparse
import importlib.util
import struct
from pathlib import Path
from types import ModuleType


def pack_string(value: str) -> bytes:
    data = value.encode("utf-8")
    return struct.pack("<H", len(data)) + data


def chunk(chunk_type: int, payload: bytes) -> bytes:
    return struct.pack("<IH", len(payload) + 6, chunk_type) + payload


def load_source(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location("pixel_art_source", path)
    if spec is None or spec.loader is None:
        raise ValueError(f"Cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rgba(hex_colour: str) -> bytes:
    value = hex_colour.removeprefix("#")
    if len(value) != 6:
        raise ValueError(f"Expected #rrggbb, got {hex_colour!r}")
    return bytes.fromhex(value) + b"\xff"


def validate(module: ModuleType) -> tuple[dict[str, str], list[list[str]], int, int]:
    palette = module.PALETTE
    frames = module.FRAMES
    if not frames or not frames[0] or not frames[0][0]:
        raise ValueError("FRAMES must contain at least one non-empty frame")
    height, width = len(frames[0]), len(frames[0][0])
    for frame in frames:
        if len(frame) != height or any(len(row) != width for row in frame):
            raise ValueError("Every frame must have identical dimensions")
        unknown = set("".join(frame)) - set(palette) - {"."}
        if unknown:
            raise ValueError(f"Missing palette entries for: {sorted(unknown)}")
    for key, colour in palette.items():
        if len(key) != 1:
            raise ValueError("PALETTE keys must be one character")
        rgba(colour)
    return palette, frames, width, height


def layer_chunk(width: int, height: int) -> bytes:
    payload = struct.pack("<HHHHHHB3x", 1, 0, 0, width, height, 0, 255)
    return chunk(0x2004, payload + pack_string("Big Fat Fish"))


def cel_chunk(frame: list[str], palette: dict[str, str], width: int, height: int) -> bytes:
    pixels = bytearray()
    for row in frame:
        for symbol in row:
            pixels.extend(b"\0\0\0\0" if symbol == "." else rgba(palette[symbol]))
    # Layer 0, origin (0, 0), full opacity, raw RGBA cel, z-index 0.
    payload = struct.pack("<HhhBHh5xHH", 0, 0, 0, 255, 0, 0, width, height)
    return chunk(0x2005, payload + pixels)


def build(module: ModuleType, frame_ms: int = 180) -> bytes:
    palette, frames, width, height = validate(module)
    encoded_frames: list[bytes] = []
    for index, frame_pixels in enumerate(frames):
        chunks = ([layer_chunk(width, height)] if index == 0 else []) + [
            cel_chunk(frame_pixels, palette, width, height)
        ]
        body = b"".join(chunks)
        header = struct.pack("<IHHH2xI", len(body) + 16, 0xF1FA, len(chunks), frame_ms, len(chunks))
        encoded_frames.append(header + body)

    frame_data = b"".join(encoded_frames)
    header = struct.pack(
        "<IHHHHHIH8xB3xHBBhhHH84x",
        128 + len(frame_data),
        0xA5E0,
        len(frames),
        width,
        height,
        32,
        1,
        frame_ms,
        0,
        0,
        1,
        1,
        0,
        0,
        width,
        height,
    )
    assert len(header) == 128
    return header + frame_data


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", type=Path, default=Path("scripts/fish.py"))
    parser.add_argument("output", nargs="?", type=Path, default=Path("assets/big-fat-fish.aseprite"))
    parser.add_argument("--frame-ms", type=int, default=180)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    data = build(load_source(args.source), args.frame_ms)
    args.output.write_bytes(data)
    print(f"Wrote {args.output} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
