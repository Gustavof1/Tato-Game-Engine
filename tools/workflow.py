"""Report the next step without mutating the project, installing dependencies or running game code."""

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from tools.build import ToolError
from tools.kits import KITS, files as kit_files
from tools.new_project import GAME, STUDIO, blank_files


def game_progress(root: Path) -> tuple[str, bool]:
    """Recognize unedited starters without relying on a title the player can change."""
    scene, script, tests = "assets/scene.json", "assets/scripts/main.lua", "tests/playtests.json"
    current = {name: (root / name).read_text(encoding="utf-8-sig") if (root / name).is_file() else ""
               for name in (scene, script, tests)}
    blank = blank_files()
    if all(current[key] == blank[key] for key in (scene, script)):
        return "empty starter", False
    has_tests = bool(current[tests].strip()) and current[tests] != blank[tests]
    if (root / "tools/kits/play.lua").is_file():
        for name in KITS:
            starter = kit_files(root, name)
            if all(current[key] == starter[key] for key in (scene, script)):
                return name, False
            if current[tests] == starter[tests]:
                has_tests = False
    return "existing", has_tests


def project_status(root: Path) -> dict:
    """Keep summaries short. Detailed player comments stay in design status and the brief."""
    plan = root / "design/plan.json"
    marker = root / GAME
    brief = (root / "docs/PROJECT.md").read_text(encoding="utf-8-sig")
    phase = re.search(r"^\*\*Phase\*\*[ \t]*[—:-][ \t]*(.+)$", brief, re.MULTILINE)
    phase = phase[1].strip() if phase else ""
    state = {"project": "game", "brief": "docs/PROJECT.md", "briefPhase": phase or "See brief"}

    def step(stage, action, command=None):
        return {**state, "stage": stage, "action": action, **({"command": command} if command else {})}

    if not plan.exists() and (root / "design/history").exists():
        raise ToolError("Review history exists. Restore design/plan.json before continuing.")
    if not plan.exists() and not marker.exists() and phase == "Template preview":
        state["project"] = "template"
        return step("pitch", "If the player only sent the link, ask for their game idea in one sentence. "
                    "With a pitch, choose a fresh sibling directory and work there.",
                    'python tools/tato.py start ../MyGame --idea "Player pitch"')

    state["scene"], has_tests = game_progress(root)
    untouched = state["scene"] == "empty starter"
    if not plan.exists():
        if not untouched:
            return step("existing", "Read the brief and inspect the existing game before changing it.",
                        "python tools/tato.py context")
        return step("outline", "Ask for the idea if missing. Begin the review in this folder.",
                    'python tools/tato.py design init --title "Working title" --idea "Player pitch"')

    result = subprocess.run([sys.executable, str(root / STUDIO), "status"], cwd=root,
                            capture_output=True, encoding="utf-8")
    if result.returncode:
        raise ToolError(result.stderr.strip())
    design = json.loads(result.stdout)
    state["title"] = design["title"]
    # Keep chat context small. The full list and reasons are opt-in.
    from tools.recommend import for_plan
    options = for_plan(root)["optional"]
    if options:
        state["toolkit"] = {"optional": [entry["tool"] for entry in options[:4]],
                            "details": "python tools/tato.py toolkit --plan"}
    if design["next"] == "draft":
        # Many topics initially share the same four empty fields. Report
        # them once for agents with a small context window.
        missing = design["missing"]
        grouped = {}
        for topic, fields in missing.get("topics", {}).items():
            grouped.setdefault(", ".join(fields), []).append(topic)
        state["missing"] = {**missing, "topics": grouped}
        return step("draft", "Fill design/plan.json with concrete proposals and match the player's style. "
                    "See docs/DESIGN.md. Build once the outline is complete.", "python tools/tato.py design build")

    state.update({key: design[key] for key in ("round", "needsAgreement", "reopened", "firstBuild", "style")})
    state["handoff"] = design["next"]
    if not design["reviewCurrent"]:
        return step("render", "Regenerate the review from the current plan and history before sharing.",
                    "python tools/tato.py design build")
    if design["style"] == "generate":
        return step("examples", "Read the feedback. Create contrasting images of the same moment using authorized "
                    "tools. Attach with design style, rebuild the review and let the player choose before coding.",
                    "python tools/tato.py design style --help")
    if design["style"] == "provide":
        return step("references", "Ask for the player's reference images if missing. Confirm what to borrow, "
                    "review the direction together and record it before implementation.")
    if design.get("legacyPrototype"):
        return step("first-build", "An earlier review requested a prototype. Check the brief for a choice of "
                    "blocks or graphics. Ask if unspecified. Keep the player's existing decisions.")
    notes = any(a["note"] or a["decision"] in ("discuss", "disagree", "alternative")
                for a in design["answers"].values())
    if design["next"] == "revise" or (design["next"] == "undecided" and not design["reopened"]
                                      and (design["message"] or notes)):
        return step("revise", "Read feedback, revise the affected proposals and share a new review.",
                    "python tools/tato.py design status")
    if design["next"] == "prototype":
        graphics = design["firstBuild"] == "graphics"
        style = next((item for item in design["styles"] if item["id"] == design["style"]), None)
        if style:
            state["selectedStyle"] = style
        direction = ("Include the chosen graphics in the first playable scene. Use toolkit for art and effects. "
                     "Check the result against the references. Keep any block-only version internal."
                     if graphics else "Use simple shapes for this rules test. Tell the player it has no finished art.")
        if untouched:
            return step("prototype", "Record the agreed playtest in docs/PROJECT.md. " + direction,
                        "python tools/tato.py toolkit" if graphics else "python tools/tato.py kit")
        if state["scene"] in KITS:
            return step("starter", "The camera starter still has its example rules. Implement the agreed loop, "
                        "controls and restart. Replace the example replays. " + direction, "python tools/tato.py context")
        if not has_tests:
            return step("replays", "Add game-specific success, failure and retry checks in tests/playtests.json. "
                        "See tests/README.md. Try the prototype before sharing it.")
        test = " --test" if shutil.which("node") else ""
        return step("playtest", "Check the current brief for later changes. For the first delivery, test the loop "
                    "before sharing out/Play.html. " + direction, "python tools/tato.py preview" + test)
    if phase and phase not in ("Design", "Template preview"):
        return step("brief", "Check the player's explicit chat decisions in docs/PROJECT.md against the open review. "
                    "Resolve any conflicts before proceeding.", "python tools/tato.py design status")
    return step("review", "Share design/Game-Design.html. Offer AI image examples and a choice between a block "
                "test and playing with graphics immediately. Accept a saved HTML, feedback JSON or chat reply. "
                "Wait for an explicit prototype request. Record chat decisions in docs/PROJECT.md.")
