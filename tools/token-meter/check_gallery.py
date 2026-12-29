"""Validate gallery pairs and theme data, without executing submissions."""

from pathlib import Path
import sys
import re
import struct

sys.path.insert(0, str(Path(__file__).resolve().parent))
import themes

ROOT = Path(__file__).resolve().parent / "gallery"


def check(root):
    paths = list(root.iterdir())
    if any(p.is_symlink() or not p.is_file() for p in paths):
        raise ValueError("Regular files only")
    names = {p.stem for p in paths if p.suffix == ".json"}
    if not names or {p.name for p in paths} != {"README.md"} | {
        name + ext for name in names for ext in (".png", ".json")
    }:
        raise ValueError("Expected JSON and PNG pairs only")
    index = (root / "README.md").read_text(encoding="utf8")
    for name in sorted(names):
        if not re.fullmatch("[a-z][a-z0-9-]{0,39}", name):
            raise ValueError("Invalid slug")
        for ext in (".json", ".png"):
            if "](" + name + ext + ")" not in index:
                raise ValueError("Missing gallery link: " + name + ext)
        with (root / (name + ".json")).open("rb") as f:
            themes.decode(f.read(8193))
        image = root / (name + ".png")
        if image.stat().st_size > 1048576:
            raise ValueError("Preview too large")
        data = image.read_bytes()
        if (
            len(data) < 33
            or not data.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
            or not all(0 < x <= 3000 for x in struct.unpack(">II", data[16:24]))
        ):
            raise ValueError("Invalid PNG header")
        offset = 8
        while offset < len(data):
            size = int.from_bytes(data[offset : offset + 4], "big")
            tag = data[offset + 4 : offset + 8]
            offset += 12 + size
            if tag in (b"tEXt", b"iTXt", b"zTXt", b"eXIf"):
                raise ValueError("Strip metadata")
            if tag == b"IEND":
                break
        if offset != len(data) or tag != b"IEND":
            raise ValueError("Invalid PNG length")
    return sorted(names)


if __name__ == "__main__":
    print("Validated:", ", ".join(check(ROOT)))
