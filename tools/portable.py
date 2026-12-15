"""Run the engine's inspection and fixed-tick commands without a local compiler."""

from contextlib import contextmanager
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from tools.build import ToolError
from tools.bundle import runtime_archive
from tools.web import runtime_files


@contextmanager
def inspector(root: Path):
    node = shutil.which("node")
    if not node:
        raise ToolError("Portable tests use Node.js. See docs/PREVIEW.md. "
                        "Use python tools/tato.py preview for an offline game without Node.")
    files = runtime_files(root)
    # Replays live outside shipping data. Never include these in Play.html.
    for path in sorted((root / "tests").rglob("*.json")):
        if path.resolve() != path or not path.is_file():
            raise ToolError(f"Use a local replay file: {path}")
        files.append(path)

    with TemporaryDirectory(prefix="tato-check-") as work:
        folder = Path(work)
        with runtime_archive(root) as runtime:
            for name in ("portable.js", "portable.wasm"):
                (folder / name).write_bytes(runtime.read(name))
        names = [p.relative_to(root).as_posix() for p in files]
        (folder / "inputs.json").write_text(json.dumps(names), encoding="utf-8")
        yield node, root / "tools/portable.cjs", folder
