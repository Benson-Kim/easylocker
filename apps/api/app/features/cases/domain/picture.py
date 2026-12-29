"""Builds a photo again from the parts that draw it. Position, camera, time, a small copy of the
picture before it was cut, and whatever was hung on at the end belong to none of them."""

import re
import struct
import zlib
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Literal

LARGEST_FILE = 3 * 1024 * 1024
MOST_PIXELS = 50_000_000
MOST_SCANS = 64

JPEG_START, PNG_START = b"\xff\xd8", b"\x89PNG\r\n\x1a\n"
START_OF_SCAN, END_OF_IMAGE, TABLES, HUFFMAN, RESTARTS = 0xDA, 0xD9, 0xDB, 0xC4, 0xDD
FRAMES = (0xC0, 0xC1, 0xC2)
EXIF, ADOBE = 0xE1, 0xEE
ORIENTATION = 0x0112
LEFT_OUT = frozenset({*range(0xE0, 0xF0), 0xFE})
_SCAN_ENDS = re.compile(rb"\xff[^\x00\xd0-\xd7]", re.DOTALL)

CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
ADAM7 = ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2))
LAST_PASS = (0, 1, 1, 2)
PIECE = 1024 * 1024

HAS_ALPHA = 0x10

Why = Literal["kind", "large", "broken"]


class NotAPictureError(ValueError):
    def __init__(self, why: Why) -> None:
        super().__init__(why)
        self.why = why


@dataclass(frozen=True)
class Picture:
    media_type: Literal["image/jpeg", "image/png", "image/webp"]
    width: int
    height: int
    content: bytes = field(repr=False)

    def __post_init__(self) -> None:
        if self.width < 1 or self.height < 1:
            raise NotAPictureError("broken")
        if self.width * self.height > MOST_PIXELS:
            raise NotAPictureError("large")


def picture_from(sent: bytes) -> Picture:
    """By what the file is, whatever its name or its sender says."""
    if len(sent) > LARGEST_FILE:
        raise NotAPictureError("large")
    try:
        if sent.startswith(JPEG_START):
            return _jpeg(sent)
        if sent.startswith(PNG_START):
            return _png(sent)
        if sent[:4] == b"RIFF" and sent[8:12] == b"WEBP":
            return _webp(sent)
    except (struct.error, IndexError, zlib.error):
        raise NotAPictureError("broken") from None
    raise NotAPictureError("kind")


def _require(is_so: object, why: Why = "broken") -> None:
    if not is_so:
        raise NotAPictureError(why)


def _jpeg(sent: bytes) -> Picture:
    kept, at, scans, turned = [JPEG_START], 2, 0, 1
    size: tuple[int, int] | None = None
    while True:
        _require(sent[at] == 0xFF)
        while sent[at] == 0xFF:
            at += 1
        marker, at = sent[at], at + 1
        if marker == END_OF_IMAGE:
            break
        (length,) = struct.unpack_from(">H", sent, at)
        body, end = sent[at + 2 : at + length], at + length
        _require(length >= 2 and end <= len(sent))
        at = end
        if marker == EXIF:
            turned = _orientation(body) or turned
        elif marker == ADOBE and len(body) >= 12 and body.startswith(b"Adobe"):
            _require(body[11] <= 1, "kind")
            kept.append(_segment(ADOBE, b"Adobe\x00\x64\x00\x00\x00\x00" + body[11:12]))
        elif marker in LEFT_OUT:
            continue
        elif marker in FRAMES:
            _require(size is None)
            depth, height, width, parts = struct.unpack_from(">BHHB", body)
            _require(depth == 8 and parts in (1, 3), "kind")
            _require(len(body) == 6 + 3 * parts)
            size = Picture("image/jpeg", width, height, b"").width, height
            kept.append(_segment(marker, body))
        elif marker == START_OF_SCAN:
            scans += 1
            _require(size is not None and scans <= MOST_SCANS)
            _require(len(body) == 4 + 2 * body[0])
            over = _SCAN_ENDS.search(sent, at)
            _require(over is not None and over.start() > at)
            until = over.start() if over else at
            kept += [_segment(marker, body), sent[at:until]]
            at = until
        else:
            _require(_is_table(marker, body), "kind")
            kept.append(_segment(marker, body))
    _require(size is not None and scans)
    width, height = size or (0, 0)
    if turned != 1:
        kept.insert(1, _segment(EXIF, _only_orientation(turned)))
    return Picture("image/jpeg", width, height, b"".join([*kept, b"\xff\xd9"]))


def _segment(marker: int, body: bytes) -> bytes:
    return struct.pack(">BBH", 0xFF, marker, len(body) + 2) + body


def _is_table(marker: int, body: bytes) -> bool:
    """Nothing but whole tables, so that no text travels behind one."""
    at = 0
    if marker == RESTARTS:
        return len(body) == 2
    if marker not in (TABLES, HUFFMAN):
        return False
    while at < len(body):
        if marker == TABLES:
            at += 129 if body[at] >> 4 else 65
        else:
            at += 17 + sum(body[at + 1 : at + 17])
    return at == len(body)


def _orientation(exif: bytes) -> int | None:
    """Read by hand and never believed: whatever is odd about it means the photo is upright."""
    if not exif.startswith(b"Exif\0\0"):
        return None
    tiff = exif[6:]
    order = {b"II": "<", b"MM": ">"}.get(tiff[:2])
    if order is None:
        return None
    try:
        (first,) = struct.unpack_from(order + "I", tiff, 4)
        (count,) = struct.unpack_from(order + "H", tiff, first)
        for number in range(min(count, 200)):
            tag, kind, _, turned = struct.unpack_from(order + "HHIH", tiff, first + 2 + 12 * number)
            if tag == ORIENTATION:
                return turned if kind == 3 and 1 <= turned <= 8 else None
    except struct.error:
        return None
    return None


def _only_orientation(turned: int) -> bytes:
    entry = struct.pack(">HHIHH", ORIENTATION, 3, 1, turned, 0)
    return b"Exif\0\0MM\0*" + struct.pack(">IH", 8, 1) + entry + bytes(4)


def _png(sent: bytes) -> Picture:
    header, parts, data = b"", dict[bytes, bytes](), list[bytes]()
    for name, body in _png_chunks(sent):
        if not header:
            _require(name == b"IHDR" and len(body) == 13)
            header = body
        elif name == b"IDAT":
            data.append(body)
        elif name in (b"PLTE", b"tRNS"):
            _require(name not in parts and not data and len(body) <= 768)
            parts[name] = body
        else:
            _require(name[0] & 0x20, "kind")
    width, height, depth, colour, packing, sieve, laced = struct.unpack(">IIBBBBB", header)
    _require(depth in DEPTHS.get(colour, ()) and (packing, sieve) == (0, 0) and laced <= 1)
    _require((colour == 3) <= (b"PLTE" in parts))
    Picture("image/png", width, height, b"")
    drawn = _whole_stream(b"".join(data), _png_size(width, height, depth * CHANNELS[colour], laced))
    chunks = [_png_chunk(b"IHDR", header)]
    chunks += [_png_chunk(name, parts[name]) for name in (b"PLTE", b"tRNS") if name in parts]
    chunks += [_png_chunk(b"IDAT", drawn), _png_chunk(b"IEND", b"")]
    return Picture("image/png", width, height, PNG_START + b"".join(chunks))


def _png_chunks(sent: bytes) -> Iterator[tuple[bytes, bytes]]:
    at = len(PNG_START)
    while True:
        length, name = struct.unpack_from(">I4s", sent, at)
        body = sent[at + 8 : at + 8 + length]
        (check,) = struct.unpack_from(">I", sent, at + 8 + length)
        _require(name.isalpha() and check == zlib.crc32(name + body))
        if name == b"IEND":
            return
        yield name, body
        at += length + 12


def _png_chunk(name: bytes, body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + name + body + struct.pack(">I", zlib.crc32(name + body))


def _png_size(width: int, height: int, bits: int, laced: int) -> int:
    passes = (*ADAM7, LAST_PASS) if laced else ((0, 0, 1, 1),)
    size = 0
    for left, top, across, down in passes:
        columns, rows = -((left - width) // across), -((top - height) // down)
        if columns > 0 and rows > 0:
            size += rows * (1 + (columns * bits + 7) // 8)
    return size


def _whole_stream(packed: bytes, size: int) -> bytes:
    """What draws exactly this many bytes, without what stands behind it. Unpacked in pieces, so
    that a small file cannot fill the memory."""
    stream, drawn, left = zlib.decompressobj(), 0, packed
    while not stream.eof:
        piece = stream.decompress(left, PIECE)
        drawn, left = drawn + len(piece), stream.unconsumed_tail
        _require(drawn <= size and (piece or stream.eof))
    _require(drawn == size)
    return packed[: len(packed) - len(stream.unused_data)]


def _webp(sent: bytes) -> Picture:
    parts = dict[bytes, bytes]()
    for name, body in _webp_chunks(sent):
        _require(name not in (b"ANIM", b"ANMF"), "kind")
        if name in (b"VP8 ", b"VP8L", b"VP8X", b"ALPH"):
            _require(name not in parts)
            parts[name] = body
    _require((b"VP8 " in parts) is not (b"VP8L" in parts))
    if b"VP8L" in parts:
        body = parts[b"VP8L"]
        (sides,) = struct.unpack_from("<I", body, 1)
        _require(body[0] == 0x2F and sides >> 29 == 0)
        width, height = (sides & 0x3FFF) + 1, (sides >> 14 & 0x3FFF) + 1
        chunks = [_webp_chunk(b"VP8L", body)]
    else:
        body = parts[b"VP8 "]
        _require(not body[0] & 1 and body[3:6] == b"\x9d\x01\x2a")
        width, height = (side & 0x3FFF for side in struct.unpack_from("<HH", body, 6))
        chunks = [_webp_chunk(b"VP8 ", body)]
        if b"ALPH" in parts:
            Picture("image/webp", width, height, b"")
            sides_of_all = (width - 1).to_bytes(3, "little") + (height - 1).to_bytes(3, "little")
            extended = bytes([HAS_ALPHA, 0, 0, 0]) + sides_of_all
            chunks = [_webp_chunk(b"VP8X", extended), _webp_chunk(b"ALPH", parts[b"ALPH"]), *chunks]
    drawn = b"WEBP" + b"".join(chunks)
    return Picture("image/webp", width, height, b"RIFF" + struct.pack("<I", len(drawn)) + drawn)


def _webp_chunks(sent: bytes) -> Iterator[tuple[bytes, bytes]]:
    (length,) = struct.unpack_from("<I", sent, 4)
    at, end = 12, 8 + length
    _require(end <= len(sent))
    while at < end:
        name, size = struct.unpack_from("<4sI", sent, at)
        _require(at + 8 + size <= end)
        yield name, sent[at + 8 : at + 8 + size]
        at += 8 + size + size % 2


def _webp_chunk(name: bytes, body: bytes) -> bytes:
    return name + struct.pack("<I", len(body)) + body + bytes(len(body) % 2)
