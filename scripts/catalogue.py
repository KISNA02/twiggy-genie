"""Load the two menu tables from files or one private deployment variable."""

import base64
import binascii
import json
import lzma
from pathlib import Path

TABLES = ("restaurants", "dishes")
MAX_BYTES = 10_000_000


def read_files(directory: Path) -> dict:
    try:
        return {
            table: json.loads((directory / f"{table}.json").read_text(encoding="utf8"))
            for table in TABLES
        }
    except FileNotFoundError:
        raise ValueError(
            "Missing private menu files. Run python -m scripts.seed with the path "
            "to the organizer ZIP, or configure the private catalogue on your host."
        ) from None


def pack(directory: Path) -> str:
    """For a private host configuration only. Never log the result."""
    data = json.dumps(read_files(directory), ensure_ascii=False, separators=(",", ":"))
    return base64.b64encode(lzma.compress(data.encode("utf8"))).decode("ascii")


def unpack(value: str) -> dict:
    """Reject malformed or oversized payloads before opening the database."""
    try:
        if len(value) > 131072:
            raise ValueError
        compressed = base64.b64decode(value, validate=True)
        decoder = lzma.LZMADecompressor(format=lzma.FORMAT_XZ, memlimit=32 * 1024**2)
        raw = decoder.decompress(compressed, max_length=MAX_BYTES + 1)
        if not decoder.eof or decoder.unused_data or len(raw) > MAX_BYTES:
            raise ValueError
        data = json.loads(raw)
        if not isinstance(data, dict) or set(data) != set(TABLES):
            raise ValueError
        if not all(isinstance(data[key], list) for key in TABLES):
            raise ValueError
        return data
    except (ValueError, binascii.Error, lzma.LZMAError, RecursionError):
        raise ValueError("Invalid private catalogue configuration.") from None
