"""Verify the portable Wasm build before using it in a browser or Node.js."""

from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from tools.build import ToolError
from tools.project_json import load_json


ARCHIVE = "runtime/tato-web.zip"
MANIFEST = "runtime/web.json"


def source_digest(root: Path) -> str:
    """Refuse stale native code, including new translation units in a game."""
    inputs = [root / "CMakeLists.txt"]
    for folder in ("app", "source", "vendor", "cmake"):
        inputs.extend(p for p in (root / folder).rglob("*") if p.is_file() and
                      (p.name == "CMakeLists.txt" or p.suffix.lower() in
                       (".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx", ".ipp",
                        ".inl", ".inc", ".tpp", ".cmake", ".in")))
    digest = sha256()
    for path in sorted(inputs, key=lambda p: p.relative_to(root).as_posix()):
        if not path.is_file() or path.resolve() != path:
            raise ToolError(f"Expected a local native input: {path}")
        # A Windows checkout and a Linux one can have different line endings.
        digest.update(path.relative_to(root).as_posix().encode() + b"\0")
        digest.update(sha256(path.read_bytes().replace(b"\r\n", b"\n")).digest())
    return digest.hexdigest()


def check_runtime(root: Path) -> None:
    archive, manifest = root / ARCHIVE, root / MANIFEST
    if not manifest.is_file() or not archive.is_file():
        raise ToolError("Missing preview runtime. Use a full Tato download or see docs/PREVIEW.md.")
    meta = load_json(manifest)
    if not isinstance(meta, dict) or meta.get("sha256") != sha256(archive.read_bytes()).hexdigest():
        raise ToolError("Preview archive mismatch. Restore the matching runtime/ from a clean Tato copy.")
    if meta.get("sources") != source_digest(root):
        raise ToolError("Native sources differ from the bundled build. Use python tools/tato.py web MyGame "
                        "--serve or rebuild the preview runtime. See docs/PREVIEW.md.")


@contextmanager
def runtime_archive(root: Path):
    check_runtime(root)
    try:
        with ZipFile(root / ARCHIVE) as engine:
            yield engine
    except (BadZipFile, KeyError) as exc:
        raise ToolError(f"Invalid runtime in {ARCHIVE}. Restore a clean copy.") from exc


def browser_loader(engine: ZipFile) -> str:
    return (engine.read("portable.js").decode("utf-8") +
            "\ncreateTato(Module).catch(error => Module.gameEnded(String(error)))\n")
