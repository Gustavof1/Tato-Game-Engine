"""Package just the portable Tato design tools for use outside the engine."""

from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / ".agents"
NAME = "tato-game-engine"
SKILL = PLUGIN / "skills" / NAME
GUIDES = {"2d": "art-2d", "3d": "art-3d", "levels": "levels", "effects": "effects", "audio": "audio",
          "ui": "interface", "images": "images"}

# Ship an explicit list so drafts, player files, credentials and generated
# caches cannot join an archive when this command runs in a customized game.
FILES = (
    "SKILL.md", "agents/openai.yaml", "scripts/review.py", "scripts/tato_design.py", "scripts/studio_theme.py",
    "assets/cover.svg", "assets/example.json", "assets/studio.css", "assets/studio.html",
    "assets/studio.js", "assets/tato.svg", "assets/topics.json",
    *(f"references/{name}.md" for name in GUIDES.values()),
)


def pack(destination: Path) -> tuple[Path, Path]:
    destination = destination.absolute()
    if destination.resolve() != destination:
        raise ValueError("Choose an ordinary output directory.")
    destination.mkdir(exist_ok=True, parents=True)
    content = {f"{NAME}/{name}": (SKILL / name).read_bytes() for name in FILES}
    plugin = {"plugin.json": (PLUGIN / "plugin.json").read_bytes(),
              **{f"skills/{name}": data for name, data in content.items()}}
    outputs = []
    with TemporaryDirectory(dir=destination) as temp:
        for kind, entries in (("skill", content), ("plugin", plugin)):
            path = destination / f"{NAME}-{kind}.zip"
            output = Path(temp) / path.name
            with ZipFile(output, "x") as archive:
                # Fixed metadata keeps repeated exports of one checkout identical.
                for name, data in sorted(entries.items()):
                    info = ZipInfo(name)
                    info.create_system = 3
                    info.external_attr = 0o100644 << 16
                    archive.writestr(info, data, compress_type=ZIP_DEFLATED)
            output.replace(path)
            outputs.append(path)
    return outputs[0], outputs[1]


if __name__ == "__main__":
    for package in pack(ROOT / "dist/agents"):
        print(package)
