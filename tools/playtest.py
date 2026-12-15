"""Game-independent checks against fixed-tick snapshots returned by Tato."""

from pathlib import Path
import json
import math
import subprocess

from tools.project_json import load_json

Runner = Path | tuple[str | Path, ...]


def report(root: Path, exe: Runner, *arguments: str) -> dict:
    # Keep stderr out of the JSON channel. Cap each run so an accidental Lua
    # loop cannot indefinitely hold the rest of an assistant's check suite.
    try:
        command = exe if isinstance(exe, tuple) else (exe,)
        result = subprocess.run([*command, *arguments], cwd=root, capture_output=True,
                                timeout=90, encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired as exc:
        raise ValueError(f"{arguments[0]} timed out after 90 seconds") from exc
    try:
        data = json.loads(result.stdout)
    except ValueError as exc:
        detail = (result.stderr or result.stdout)[-1000:]
        raise ValueError(f"{arguments[0]} returned no valid JSON (exit {result.returncode}). {detail}") from exc
    if not isinstance(data, dict) or data.get("ok") is not True or result.returncode:
        detail = data.get("error", result.stderr[-1000:]) if isinstance(data, dict) else "Expected an object"
        raise ValueError(f"{arguments[0]} failed. {detail}")
    return data


def compare(expected, actual, tolerance: float, path: str = "snapshot") -> None:
    """Assert a partial object. Lists are exact length, with numeric tolerance."""
    if isinstance(expected, dict) and isinstance(actual, dict):
        for key, value in expected.items():
            if key not in actual:
                raise ValueError(f"{path}.{key} missing")
            compare(value, actual[key], tolerance, f"{path}.{key}")
        return
    if isinstance(expected, list) and isinstance(actual, list) and len(expected) == len(actual):
        for i, (left, right) in enumerate(zip(expected, actual)):
            compare(left, right, tolerance, f"{path}[{i}]")
        return
    # Python considers True == 1. Visibility and quit flags must be actual booleans.
    if type(expected) in (int, float) and type(actual) in (int, float):
        if math.isclose(expected, actual, rel_tol=0, abs_tol=tolerance):
            return
    elif type(expected) is type(actual) and expected == actual:
        return
    raise ValueError(f"{path} expected {expected!r}, got {actual!r}")


def cases(root: Path) -> list[dict]:
    file = root / "tests/playtests.json"
    if not file.exists():
        return []
    try:
        tests = load_json(file)
    except ValueError as error:
        raise ValueError(f"tests/playtests.json: {error}") from error
    if not isinstance(tests, list) or not tests:
        raise ValueError("tests/playtests.json needs a nonempty list of cases")
    names = set()
    for index, case in enumerate(tests):
        label = f"tests/playtests.json[{index}]"
        if not isinstance(case, dict) or set(case) - {"name", "scene", "ticks", "input", "expect", "tolerance"}:
            raise ValueError(f"{label} is invalid or has unknown fields")
        name = case.get("name")
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError(f"{label} needs a unique name")
        names.add(name)
        if type(case.get("ticks")) is not int or not 0 <= case["ticks"] <= 36000:
            raise ValueError(f"{name} needs an integer tick count in [0, 36000]")
        tolerance = case.get("tolerance", 0.01)
        if type(tolerance) not in (int, float) or not math.isfinite(tolerance) or tolerance < 0:
            raise ValueError(f"{name} needs a finite, nonnegative tolerance")
        if not isinstance(case.get("expect"), dict) or not case["expect"]:
            raise ValueError(f"{name} needs an expected snapshot subset")
        for key in ("scene", "input"):
            if key in case and (not isinstance(case[key], str) or not case[key]):
                raise ValueError(f"{name} needs a file path for {key}")
    return tests


def play(root: Path, exe: Runner, case: dict) -> None:
    args = ["--simulate", str(case["ticks"]), case.get("scene", "assets/scene.json")]
    if "input" in case:
        args.append(case["input"])
    snapshot = report(root, exe, *args)
    # An early quit or level transition should be intentional in the expectation.
    expected = {"quit": False, "nextScene": "", **case["expect"]}
    compare(expected, snapshot, case.get("tolerance", 0.01), case["name"])
