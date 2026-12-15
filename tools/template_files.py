"""Regenerate the ZIP export list from the staged template. Run after adding or removing files."""

from io import BytesIO
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.build import ROOT
from tools.new_project import GAME, MANIFEST


def staged_paths() -> list[str]:
    # Let Git apply export-ignore exactly as the clone exporter does.
    tree = subprocess.check_output(["git", "write-tree"], cwd=ROOT, text=True).strip()
    data = subprocess.check_output(["git", "archive", "--format=zip", tree], cwd=ROOT)
    with ZipFile(BytesIO(data)) as archive:
        return sorted({MANIFEST, *(f.filename for f in archive.infolist() if not f.is_dir())})


if __name__ == "__main__":
    if not (ROOT / ".git").exists() or (ROOT / GAME).exists():
        sys.exit("Run in the engine's Git clone, after staging file additions and removals.")
    files = staged_paths()
    (ROOT / MANIFEST).write_text("\n".join(files) + "\n", encoding="utf-8", newline="\n")
    print(f"Review and stage {MANIFEST} ({len(files)} engine files).")
