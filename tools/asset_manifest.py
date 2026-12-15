"""Offline checks for the game media shipped by Tato. See docs/ASSETS.md."""

from pathlib import Path

from tools.project_json import load_json

MANIFEST = "assets/credits.json"
ORIGINS = ("user", "library", "generated", "external-ai")

# These are coverage checks, not a promise that every format can be loaded.
# Include sidecars and source formats because CMake ships the entire asset tree.
MEDIA = frozenset("""
    .png .jpg .jpeg .bmp .gif .tga .tif .tiff .webp .svg .dds .ktx .ktx2 .hdr .exr
    .glb .gltf .bin .obj .mtl .fbx .dae .ply .stl .blend .usd .usdz .ozz
    .wav .mp3 .flac .ogg .opus .aac .m4a .aiff .aif .mid .midi .mp4 .mov .webm
    .ttf .otf .woff .woff2 .psd .ase .aseprite
""".split())


def _inventory(root: Path, errors: list[str]) -> dict[str, str]:
    """Use the actual directory entries so even Windows catches case errors."""
    assets = root / "assets"
    if not assets.is_dir() or assets.resolve() != assets:
        errors.append("Expected an assets/ directory inside the project.")
        return {}

    paths = {}
    pending = [assets]
    while pending:
        for file in sorted(pending.pop().iterdir()):
            name = file.relative_to(root).as_posix()
            # Never traverse directory links or junctions. A linked file must
            # stay inside the asset tree even when the link chain is indirect.
            target = file.resolve()
            if not target.is_relative_to(assets) or (file.is_dir() and target != file):
                errors.append(f"{name}: use a local path inside assets/ without directory links")
            elif file.is_dir():
                pending.append(file)
            elif file.is_file():
                key = name.casefold()
                if key in paths:
                    errors.append(f"{name}: case collision with {paths[key]}")
                else:
                    paths[key] = name
            else:
                errors.append(f"{name}: expected a regular file")
    return paths


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _asset_path(value: object) -> bool:
    if not isinstance(value, str) or not value.startswith("assets/"):
        return False
    if any(c in value for c in "\\:\r\n\0"):
        return False
    return all(part not in ("", ".", "..") for part in value.split("/"))


def check_assets(root: Path) -> list[str]:
    """Report missing, inconsistent or uncredited media without modifying files."""
    errors: list[str] = []
    try:
        root = root.resolve()
        paths = _inventory(root, errors)
        media = {name for name in paths.values() if Path(name).suffix.lower() in MEDIA}
        if MANIFEST not in paths:
            if media:
                first = min(media)
                errors.append(f"{MANIFEST}: add credits for {len(media)} media file(s) "
                              f"including {first}. See docs/ASSETS.md")
            return errors
        if paths[MANIFEST] != MANIFEST:
            return errors + [f"{paths[MANIFEST]}: rename to {MANIFEST}"]
        data = load_json(root / MANIFEST)
    except (OSError, RuntimeError, ValueError) as exc:
        return errors + [f"{MANIFEST}: {exc}"]

    if not isinstance(data, dict) or not isinstance(data.get("assets"), list):
        return errors + [f"{MANIFEST}: expected an object with an assets array"]
    if set(data) - {"$schema", "assets"} or ("$schema" in data and not _text(data["$schema"])):
        errors.append(f"{MANIFEST}: allowed fields are assets and an optional $schema string")

    seen = set()
    for index, item in enumerate(data["assets"]):
        label = f"{MANIFEST} assets[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{label}: expected an object")
            continue
        unknown = set(item) - {"files", "origin", "source", "rights", "attribution", "notes"}
        if unknown:
            errors.append(f"{label}: unknown fields {', '.join(sorted(unknown))}")
        if item.get("origin") not in ORIGINS:
            errors.append(f"{label}: origin must be one of {', '.join(ORIGINS)}")
        for key in ("source", "rights"):
            if not _text(item.get(key)):
                errors.append(f"{label}: provide {key} as nonempty text")
        if "attribution" not in item or (item["attribution"] is not None and not _text(item["attribution"])):
            errors.append(f"{label}: provide attribution text or explicit null when none is required")
        if "notes" in item and not isinstance(item["notes"], str):
            errors.append(f"{label}: notes must be text")

        files = item.get("files")
        if not isinstance(files, list) or not files:
            errors.append(f"{label}: list at least one asset in files")
            continue
        for name in files:
            # Compare against the inventory. Never open a path supplied by JSON.
            if not _asset_path(name):
                errors.append(f"{label}: invalid asset path {name!r}")
                continue
            key = name.casefold()
            if key in seen:
                errors.append(f"{label}: duplicate file {name}")
            seen.add(key)
            actual = paths.get(key)
            if actual is None:
                errors.append(f"{label}: missing file {name}")
            elif actual != name:
                errors.append(f"{label}: case mismatch for {name}, use {actual}")

    for name in sorted(media):
        if name.casefold() not in seen:
            errors.append(f"{MANIFEST}: missing credit for {name}")
    return errors
