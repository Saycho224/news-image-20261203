"""news-image-20261203 entry program.

Copies the entry image beside this file to the make.fun output directory
($MAKEFUN_OUTPUT_DIR, else /output) as entry.png, then verifies the copy is
byte-identical to the source by SHA-256. Standard library only; no network,
no subprocess, no eval, no dynamic imports.
"""

import hashlib
import os
import shutil
import sys
from pathlib import Path

MAX_BYTES = 1_048_576
MAX_WIDTH = 1024
MAX_HEIGHT = 1024


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def picture_size(data: bytes):
    """Width and height from a PNG IHDR or a JPEG frame header, else None."""
    png_magic = bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])
    if len(data) >= 24 and data[:8] == png_magic and data[12:16] == b"IHDR":
        width = int.from_bytes(data[16:20], "big")
        height = int.from_bytes(data[20:24], "big")
        return width, height
    if len(data) < 3 or data[0] != 0xFF or data[1] != 0xD8 or data[2] != 0xFF:
        return None
    at = 2
    while at + 9 <= len(data) and data[at] == 0xFF:
        marker = data[at + 1]
        if marker == 0xFF:
            at += 1
        elif marker == 0x01 or 0xD0 <= marker <= 0xD8:
            at += 2
        elif 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height = int.from_bytes(data[at + 5:at + 7], "big")
            width = int.from_bytes(data[at + 7:at + 9], "big")
            return width, height
        elif marker in (0xD9, 0xDA):
            return None
        else:
            at += 2 + int.from_bytes(data[at + 2:at + 4], "big")
    return None


def gate_warnings(path: Path) -> list:
    """Gate-limit problems with the picture, as human-readable lines."""
    size = path.stat().st_size
    problems = []
    if size > MAX_BYTES:
        problems.append(
            f"picture cap: entry.png is {size:,} bytes (max {MAX_BYTES:,})"
        )
    with path.open("rb") as handle:
        head = handle.read(4 * 1024 * 1024)
    dims = picture_size(head)
    if dims is None:
        problems.append(
            "picture: entry.png is neither a PNG nor a JPEG whose size "
            "can be read (by its first bytes, whatever its name says)"
        )
    elif dims[0] > MAX_WIDTH or dims[1] > MAX_HEIGHT:
        problems.append(
            f"picture cap: entry.png is {dims[0]}x{dims[1]} pixels "
            f"(max {MAX_WIDTH}x{MAX_HEIGHT})"
        )
    return problems


def main() -> int:
    here = Path(__file__).resolve().parent
    source = here / "entry.png"
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"

    expected = sha256_of(source)
    shutil.copyfile(source, target)
    actual = sha256_of(target)
    if actual != expected:
        print(
            f"main.py: copied entry.png but sha256 mismatch: "
            f"expected {expected}, got {actual}",
            file=sys.stderr,
        )
        return 1

    for line in gate_warnings(target):
        print(f"main.py: {line}", file=sys.stderr)
    with target.open("rb") as handle:
        head = handle.read(4 * 1024 * 1024)
    dims = picture_size(head)
    dims_text = f", {dims[0]}x{dims[1]} pixels" if dims else ""
    print(f"main.py: wrote {target} ({source.stat().st_size:,} bytes"
          f"{dims_text}, sha256 {actual})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
