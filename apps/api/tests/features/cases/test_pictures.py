"""A photo from a phone says where somebody lives. What we keep is built anew from the parts that
draw it."""

import struct
import zlib

import pytest
from devdb.photos import CAMERA, CMYK_JPEG, GIF, JPEG, MOVING_WEBP, PNG, WEBP

from app.features.cases.domain.picture import (
    LARGEST_FILE,
    MOST_SCANS,
    NotAPictureError,
    picture_from,
)

PHOTOS = {"image/jpeg": JPEG, "image/png": PNG, "image/webp": WEBP}
EACH = pytest.mark.parametrize("media_type", PHOTOS)


def why(sent: bytes) -> str:
    with pytest.raises(NotAPictureError) as refused:
        picture_from(sent)
    return refused.value.why


def png(width: int, height: int, drawn: bytes, *more: tuple[bytes, bytes], laced: int = 0) -> bytes:
    def chunk(name: bytes, body: bytes) -> bytes:
        return (
            struct.pack(">I", len(body)) + name + body + struct.pack(">I", zlib.crc32(name + body))
        )

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, laced)
    chunks = [(b"IHDR", header), *more, (b"IDAT", zlib.compress(drawn)), (b"IEND", b"")]
    return b"\x89PNG\r\n\x1a\n" + b"".join(chunk(*one) for one in chunks)


@EACH
def test_position_camera_and_comments_are_gone_and_the_size_stays(media_type) -> None:
    sent = PHOTOS[media_type]
    picture = picture_from(sent)
    assert (picture.media_type, picture.width, picture.height) == (media_type, 16, 8)
    assert CAMERA in sent
    assert CAMERA not in picture.content
    assert picture_from(picture.content).content == picture.content


def test_a_photo_taken_sideways_still_stands_upright() -> None:
    """How it was held is the one thing kept, in a new note of its own."""
    kept = picture_from(JPEG).content
    note = b"Exif\0\0MM\0*\0\0\0\x08\0\x01\x01\x12\0\x03\0\0\0\x01\0\x06\0\0\0\0\0\0"
    assert kept.count(b"Exif") == 1
    assert note in kept


@pytest.mark.parametrize(
    "broken", [b"II*\0\xff\xff\xff\xff", b"MM\0*\0\0\0\x08\xff\xff", b"??", b""]
)
def test_a_broken_note_about_the_camera_spoils_no_photo(broken) -> None:
    note = b"Exif\0\0" + broken
    odd = JPEG[:2] + b"\xff\xe1" + struct.pack(">H", len(note) + 2) + note + JPEG[2:]
    assert picture_from(odd).content == picture_from(JPEG).content


@EACH
@pytest.mark.parametrize("hung_on", [b"<script>alert(1)</script>", b"PK\x03\x04 a program"])
def test_what_hangs_behind_the_picture_is_cut_off(media_type, hung_on) -> None:
    assert hung_on not in picture_from(PHOTOS[media_type] + hung_on).content


@pytest.mark.parametrize(
    "sent",
    [
        b"",
        b"%PDF-1.7",
        b"MZ\x90\x00",
        b"<svg xmlns='http://www.w3.org/2000/svg' onload='alert(1)'/>",
        b"<html><script>alert(1)</script>",
        b"\x00\x00\x00\x18ftypheic",
        GIF,
        MOVING_WEBP,
        CMYK_JPEG,
    ],
)
def test_what_is_no_photo_is_refused_whatever_it_is_called(sent) -> None:
    assert why(sent) == "kind"


@EACH
def test_half_a_photo_is_refused(media_type) -> None:
    sent = PHOTOS[media_type]
    assert why(sent[: len(sent) // 2]) in {"broken", "kind"}


def test_every_way_to_cut_or_change_one_ends_in_an_answer() -> None:
    """Never in a crash, and never with what should be gone."""
    for sent in PHOTOS.values():
        for at in range(len(sent)):
            for changed in (
                sent[:at],
                sent[:at] + b"\xff" + sent[at + 1 :],
                sent[:at] + sent[at + 1 :],
            ):
                try:
                    kept = picture_from(changed).content
                except NotAPictureError:
                    continue
                assert CAMERA not in kept


def test_a_small_file_cannot_fill_the_memory() -> None:
    assert why(png(10, 10, bytes(20_000_000))) == "broken"
    assert why(png(60_000, 60_000, b"")) == "large"
    assert why(b"\xff\xd8" + bytes(LARGEST_FILE)) == "large"


def test_a_picture_that_is_drawn_too_often_is_refused() -> None:
    start = JPEG.index(b"\xff\xda")
    again = JPEG[:start] + JPEG[start:-2] * (MOST_SCANS + 1) + JPEG[-2:]
    assert why(again) == "broken"


def test_text_between_the_tables_or_in_an_unknown_part_does_not_travel_along() -> None:
    table = JPEG.index(b"\xff\xdb")
    (length,) = struct.unpack_from(">H", JPEG, table + 2)
    longer = struct.pack(">H", length + 6) + JPEG[table + 4 : table + 2 + length] + b"secret"
    assert why(JPEG[: table + 2] + longer + JPEG[table + 2 + length :]) in {"broken", "kind"}
    assert why(png(1, 1, bytes(4), (b"EVIL", b"secret"))) == "kind"
    assert b"secret" not in picture_from(png(1, 1, bytes(4), (b"quIt", b"secret"))).content


def test_a_png_that_comes_in_seven_passes_is_measured_right() -> None:
    lines_in_all_passes = 11
    drawn = bytes(5 * 5 * 3 + lines_in_all_passes)
    assert picture_from(png(5, 5, drawn, laced=1)).width == 5
    assert why(png(5, 5, drawn[1:], laced=1)) == "broken"
