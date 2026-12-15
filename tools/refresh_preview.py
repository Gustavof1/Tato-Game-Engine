"""Rebuild the portable runtime after a native engine change. Requires Emscripten."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.build import DEFAULT_JOBS, ROOT, ToolError
from tools.bundle import ARCHIVE, MANIFEST, source_digest
from tools.web import BIN, build_game, sdk_root


def refresh() -> None:
    sdk = sdk_root()
    before = source_digest(ROOT)
    build_game(sdk, DEFAULT_JOBS, configure=True, target="tato_preview")
    if source_digest(ROOT) != before:
        raise ToolError("Native inputs changed during the build. Re-run refresh_preview.py.")
    # Only the engine, its loader and notices belong in this archive.
    # Avoid timestamps, machine paths, game data and permissions from the host.
    payload = {name: (BIN / name).read_bytes() for name in ("portable.js", "portable.wasm")}
    # The SDK writes two host-specific line endings in its JS wrapper.
    # Normalize text only so the two supported build hosts agree byte for byte.
    payload["portable.js"] = payload["portable.js"].replace(b"\r\n", b"\n")
    for path in sorted((ROOT / "notices").rglob("*.txt")):
        payload[path.relative_to(ROOT).as_posix()] = path.read_bytes().replace(b"\r\n", b"\n")
    payload["notices/Emscripten.txt"] = (sdk / "LICENSE").read_bytes().replace(b"\r\n", b"\n")
    for key in ("LICENSE", "THIRD_PARTY.md"):
        payload[key] = (ROOT / key).read_bytes().replace(b"\r\n", b"\n")
    stream = BytesIO()
    with ZipFile(stream, "w") as bundle:
        for name, data in sorted(payload.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    meta = {"emscripten": (sdk / "emscripten-version.txt").read_text().strip().strip('"'),
            "sources": before, "sha256": sha256(stream.getvalue()).hexdigest()}
    (ROOT / ARCHIVE).parent.mkdir(exist_ok=True)
    (ROOT / ARCHIVE).write_bytes(stream.getvalue())
    (ROOT / MANIFEST).write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Updated {ARCHIVE} and {MANIFEST}. Test python tools/tato.py preview.")


if __name__ == "__main__":
    try:
        refresh()
    except (OSError, ValueError, ToolError) as error:
        sys.exit(str(error))
