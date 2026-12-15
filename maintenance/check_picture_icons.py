"""Check the Picture Cards menu icons using the Python standard library."""

from hashlib import sha256
import json
from pathlib import Path
import struct
import zlib


ROOT = Path(__file__).resolve().parents[1]
ICON_DIR = Path("img/dict/pictures")


def check_png(data):
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("expected PNG")
    offset = 8
    alpha = False
    ended = False
    while offset < len(data):
        length, kind = struct.unpack_from(">I4s", data, offset)
        end = offset + 8 + length
        crc, = struct.unpack_from(">I", data, end)
        if crc != zlib.crc32(data[offset + 4:end]):
            raise ValueError("incorrect PNG checksum")
        payload = data[offset + 8:end]
        if offset == 8:
            if kind != b"IHDR" or struct.unpack_from(">II", payload) != (256, 256):
                raise ValueError("expected 256 x 256 pixels")
            alpha = payload[9] in (4, 6)
        if kind == b"tRNS":
            alpha = True
        offset = end + 4
        if kind == b"IEND":
            ended = True
            break
    if not alpha or not ended or offset != len(data):
        raise ValueError("expected a complete transparent PNG")


def main():
    menu = json.loads((ROOT / "module/hello_module.json").read_text(encoding="utf-8-sig"))
    seen = {}
    total = 0
    for category in menu["cats"]:
        for activity in category["activities"]:
            icon = Path(activity["img"].lstrip("/"))
            if icon.parent != ICON_DIR or icon.suffix != ".png":
                raise ValueError(f"Expected a dedicated menu icon for {activity['name']}")
            data = (ROOT / icon).read_bytes()
            try:
                check_png(data)
            except (struct.error, ValueError) as error:
                raise ValueError(f"{icon}: {error}") from error
            digest = sha256(data).digest()
            if digest in seen:
                raise ValueError(f"{activity['name']} shares an icon with {seen[digest]}")
            seen[digest] = activity["name"]
            total += len(data)
    if not seen:
        raise ValueError("No picture icons found")
    print(f"{len(seen)} unique picture icons, {total:,} bytes total, "
          f"{total / len(seen):,.0f} bytes per icon on average")


if __name__ == "__main__":
    main()
