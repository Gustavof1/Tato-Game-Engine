"""The game idea and the player's responses have different owners."""

from base64 import b64decode, b64encode
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re


DECISIONS = ("", "agree", "disagree", "discuss", "defer", "alternative")
TOPIC_FIELDS = {"id", "label", "core", "question", "proposal", "why", "alternative", "test"}
OPTIONAL_FIELDS = {"reply", "fromPlayer", "references", "palette"}
PLAN_FIELDS = {"version", "project", "language", "title", "idea", "loop", "topics"}
FEEDBACK_FIELDS = {"version", "project", "round", "revision", "answers", "message", "next"}
BUILD_CHOICES = ("undecided", "blocks", "graphics")
STYLE_CHOICES = ("undecided", "generate", "provide", "description")
NO_PREFERENCE = {"firstBuild": "undecided", "style": "undecided"}
# Four encoded thumbnails should still leave room for the GDD, feedback
# and a previous round of notes within the 8 MB portable review limit.
IMAGE_LIMIT = 900_000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_fields(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, f"Duplicate JSON field {key!r}")
        obj[key] = value
    return obj


def parse(text):
    try:
        return json.loads(text, object_pairs_hook=unique_fields)
    except RecursionError as error:
        raise ValueError("JSON nesting is too deep.") from error


def read(file: Path):
    require(file.stat().st_size <= 8_000_000, f"{file.name} exceeds 8 MB.")
    return file.read_text(encoding="utf-8-sig")


def valid_text(value, label, limit=4000, optional=False):
    require(isinstance(value, str) and (optional or value.strip()), f"Fill in {label}.")
    require(len(value) <= limit and "\x00" not in value, f"Check {label} (up to {limit} characters).")
    value.encode("utf-8")  # Reject unpaired surrogates before updating any file.


def image_url(content: bytes):
    """Use a known raster type from the bytes, never a supplied extension or URL."""
    require(len(content) <= IMAGE_LIMIT, f"Use a smaller style image (up to {IMAGE_LIMIT} bytes).")
    if (content.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
            and content.endswith(b"IEND\xae\x42\x60\x82")):
        kind = "png"
    elif content.startswith(b"\xff\xd8\xff") and content.endswith(b"\xff\xd9"):
        kind = "jpeg"
    elif (content.startswith(b"RIFF") and content[8:12] == b"WEBP"
          and content[12:16] in (b"VP8 ", b"VP8L", b"VP8X")
          and int.from_bytes(content[4:8], "little") == len(content) - 8):
        kind = "webp"
    else:
        raise ValueError("Use a PNG, JPEG or WebP style image.")
    return f"data:image/{kind};base64," + b64encode(content).decode("ascii")


def validate_styles(entries):
    require(isinstance(entries, list) and len(entries) <= 4, "Use up to four style images.")
    seen = set()
    for item in entries:
        require(isinstance(item, dict) and set(item) == {"id", "label", "description", "image"},
                "Each style needs id, label, description and image.")
        key = item["id"]
        require(isinstance(key, str) and re.fullmatch(r"[a-z][a-z0-9-]{0,47}", key)
                and key not in seen and key not in STYLE_CHOICES and key not in ("constructor", "prototype"),
                "Choose a unique lowercase style ID, e.g. ink-wash.")
        seen.add(key)
        valid_text(item["label"], f"{key}.label", 80)
        valid_text(item["description"], f"{key}.description", 500)
        # A returned HTML page must never instruct the importer to fetch a
        # URL or read a local path. Only the editable source can use files.
        url = item["image"]
        require(isinstance(url, str) and len(url) <= 4 * ((IMAGE_LIMIT + 2) // 3) + 24
                and url.startswith(("data:image/png;base64,", "data:image/jpeg;base64,", "data:image/webp;base64,")),
                "Expected an embedded style image. Use design style to attach a local thumbnail.")
        require(image_url(b64decode(url.partition(",")[2], validate=True)) == url,
                "The style image does not match its data URL.")


def validate_theme(theme):
    # Accept colors and geometry, never executable markup, URLs or CSS.
    required = {"name", "backdrop", "accent", "type"}
    require(isinstance(theme, dict) and required <= set(theme) <= required | {"art", "symbol"},
            "A theme needs name, backdrop, accent and type. Optional fields are art and symbol.")
    valid_text(theme["name"], "theme.name", 54)
    require(theme["type"] in ("serif", "rounded", "mono", "sans"), "Choose serif, rounded, mono or sans.")
    for key in ("accent", "backdrop"):
        valid_text(theme[key], "theme." + key, 7)
        require(re.fullmatch(r"#[0-9a-fA-F]{6}", theme[key]), f"Use #RRGGBB for theme.{key}.")
    if "symbol" in theme:
        valid_text(theme["symbol"], "theme.symbol", 5)
    art = theme.get("art", [])
    require(isinstance(art, list) and len(art) <= 40, "Use at most 40 paths for theme.art.")
    for path in art:
        require(isinstance(path, dict) and set(path) == {"d", "fill"}, "Expected d and fill in theme.art.")
        valid_text(path["d"], "path coordinates", 2200)
        valid_text(path["fill"], "path color", 7)
        require(re.fullmatch(r"[Mm][MmZzLlHhVvCcSsQqTtAa0-9., +\-\n]+", path["d"])
                and re.fullmatch(r"#[0-9a-fA-F]{6}", path["fill"]),
                "Use only SVG path coordinates in d and #RRGGBB in fill.")


def validate_plan(plan, draft=False):
    """In a draft, collect all empty answers but still reject malformed data."""
    missing = {}
    require(isinstance(plan, dict) and PLAN_FIELDS <= set(plan) <= PLAN_FIELDS | {"theme", "coverLine", "styles"},
            "Unexpected plan fields. See design init.")
    validate_styles(plan.get("styles", []))
    if "coverLine" in plan:
        valid_text(plan["coverLine"], "coverLine", 160)
    if "theme" in plan:
        validate_theme(plan["theme"])
    require(type(plan["version"]) is int and plan["version"] == 1, "Unsupported design version.")
    require(plan["language"] in ("en", "pt-BR"), "Choose en or pt-BR for the interface.")
    require(isinstance(plan["project"], str) and re.fullmatch(r"[a-z0-9-]{1,64}", plan["project"]),
            "Keep the project ID generated by design init.")
    valid_text(plan["title"], "title", 120)
    valid_text(plan["idea"], "the player's original idea", 16000)
    require(isinstance(plan["loop"], list) and len(plan["loop"]) <= 5,
            "Give the playable loop 2 to 5 short actions.")
    if len(plan["loop"]) < 2:
        require(draft, "Give the playable loop 2 to 5 short actions.")
        missing["loop"] = "Give the playable loop 2 to 5 short actions."
    for beat in plan["loop"]:
        valid_text(beat, "each action in loop", 100)
    topics = plan["topics"]
    require(isinstance(topics, list) and 1 <= len(topics) <= 40, "Use 1 to 40 focused topics.")
    seen = set()
    for index, topic in enumerate(topics, 1):
        require(isinstance(topic, dict) and TOPIC_FIELDS <= set(topic) <= TOPIC_FIELDS | OPTIONAL_FIELDS,
                f"Check topic {index} fields against the starter plan.")
        key = topic["id"]
        require(isinstance(key, str) and re.fullmatch(r"[a-z][a-z0-9-]{0,47}", key)
                and key not in seen and key not in ("review", "constructor", "prototype"),
                f"Topic {index} needs a unique lowercase ID.")
        seen.add(key)
        require(type(topic["core"]) is bool, f"{key}.core must be true or false.")
        for field in ("label", "question", "proposal", "why", "alternative", "test"):
            if draft and isinstance(topic[field], str) and not topic[field].strip():
                missing.setdefault("topics", {}).setdefault(key, []).append(field)
                continue
            valid_text(topic[field], f"{key}.{field}", 80 if field == "label" else 4000)
        for field in ("fromPlayer", "reply"):
            valid_text(topic.get(field, ""), f"{key}.{field}", optional=True)
        # References are descriptions, so a review can travel without any
        # remote files. Only literal hex colors may reach the style attribute.
        for group, fields in (("references", ("name", "lesson")), ("palette", ("hex", "role"))):
            entries = topic.get(group, [])
            require(isinstance(entries, list) and len(entries) <= 8, f"Use up to eight {key}.{group} entries.")
            for entry in entries:
                require(isinstance(entry, dict) and set(entry) == set(fields), f"Expected {fields} in {key}.{group}.")
                for field in fields:
                    valid_text(entry[field], f"{key}.{group}.{field}", 500)
                if group == "palette":
                    require(re.fullmatch(r"#[0-9a-fA-F]{6}", entry["hex"]), "Expected a color like #22CFAC.")
    require(any(topic["core"] for topic in topics), "Mark at least one first-playtest topic as core.")
    return missing


def fingerprint(plan):
    text = json.dumps(plan, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return sha256(text.encode("utf-8")).hexdigest()


def blockers(plan, answers):
    return [topic["id"] for topic in plan["topics"] if topic["core"]
            and answers.get(topic["id"], {}).get("decision") != "agree"]


def validate_feedback(data, plan, number=None):
    # Older v1 exports predate the choice of first build. Keep them readable
    # without treating the absence of a preference as consent to a block test.
    legacy = isinstance(data, dict) and set(data) == FEEDBACK_FIELDS and "styles" not in plan
    require(legacy or (isinstance(data, dict) and set(data) == FEEDBACK_FIELDS | NO_PREFERENCE.keys()),
            "Expected a Tato feedback export.")
    require(type(data["version"]) is int and data["version"] == 1, "Unsupported feedback version.")
    require(data["project"] == plan["project"], "Feedback belongs to another project.")
    # A standalone handoff carries its own starting round. Normal imports
    # must also match the local sequence, including skipped or repeated files.
    require(type(data["round"]) is int and 0 < data["round"] < 2**53
            and (number is None or data["round"] == number) and data["revision"] == fingerprint(plan),
            "This review is stale or already imported. Compare notes with the current plan before proceeding.")
    require(data["next"] in ("", "revise", "prototype"), "Unknown handoff choice.")
    answers = data["answers"]
    ids = {topic["id"] for topic in plan["topics"]}
    require(isinstance(answers, dict) and set(answers) <= ids, "Feedback contains an unknown topic.")
    for key, answer in answers.items():
        require(isinstance(answer, dict) and set(answer) == {"decision", "note"}
                and answer["decision"] in DECISIONS, f"Invalid response for {key}.")
        valid_text(answer["note"], key + ".note", 8000, optional=True)
    valid_text(data["message"], "overall note", 8000, optional=True)
    require(data["next"] != "prototype" or not blockers(plan, answers),
            "A prototype handoff requires agreement on the first-playtest topics.")
    if not legacy:
        require(data["firstBuild"] in BUILD_CHOICES, "Unknown first build choice.")
        require(data["style"] in STYLE_CHOICES or any(data["style"] == s["id"] for s in plan.get("styles", [])),
                "Unknown visual style choice.")
        require(data["next"] != "prototype" or data["firstBuild"] != "undecided",
                "Choose blocks or graphics for the first build before requesting it.")
        require(data["next"] != "prototype" or data["style"] not in ("generate", "provide"),
                "Review the requested examples or references before asking for the first build.")
        if data["next"] == "prototype" and data["firstBuild"] == "graphics" and plan.get("styles"):
            require(data["style"] != "undecided", "Choose a picture or use your description for the graphics.")


def for_review(plan, number, previous=None):
    """Carry choices across unchanged proposals. Never extend consent to new scope."""
    revision = fingerprint(plan)
    data = {"version": 1, "project": plan["project"], "round": number, "revision": revision,
            "answers": {}, "message": "", "next": "", **NO_PREFERENCE}
    changes = {}
    if previous:
        old, feedback = previous["plan"], previous["feedback"]
        require(old["project"] == plan["project"], "This history belongs to a different game.")
        if feedback["revision"] == revision:
            data.update(feedback, round=number)
            if "firstBuild" not in feedback and feedback["next"] == "prototype":
                data["next"] = ""  # Ask which route the player expected in an older review.
            return data, changes
        by_id = {t["id"]: t for t in old["topics"]}
        idea_changed = plan["idea"] != old["idea"]
        if not idea_changed:
            data["firstBuild"] = feedback.get("firstBuild", "undecided")
            selected = feedback.get("style", "undecided")
            before, after = old.get("styles", []), plan.get("styles", [])
            # Keep a specific preference only for exactly the same picture
            # and caption. A new board answers a request for examples.
            if (selected == "description" or before == after
                    or any(item["id"] == selected and item in before for item in after)):
                data["style"] = selected
        for topic in plan["topics"]:
            key = topic["id"]
            earlier = by_id.get(key)
            if not earlier:
                continue
            answer = feedback["answers"].get(key)
            if idea_changed or (topic["core"] and plan["loop"] != old["loop"]) or earlier != topic:
                changes[key] = {"proposal": earlier["proposal"], "answer": answer}
            elif answer:
                data["answers"][key] = answer
    return data, changes


class DataReader(HTMLParser):
    """Only read the data island. A returned HTML file is never executed or copied into the app."""
    def __init__(self, name):
        super().__init__()
        self.name = name
        self.found = False
        self.reading = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script" and attrs.get("id") == "tato-" + self.name:
            require(not self.found and attrs.get("type") == "application/json", f"Ambiguous {self.name} block.")
            self.found = self.reading = True

    def handle_data(self, data):
        if self.reading:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "script":
            self.reading = False


def data_block(source, name):
    reader = DataReader(name)
    reader.feed(source)
    reader.close()
    require(reader.found and not reader.reading, f"Missing complete Tato {name} block.")
    return parse("".join(reader.parts))


def read_feedback(file: Path):
    source = read(file)
    return data_block(source, "feedback") if file.suffix.lower() in (".html", ".htm") else parse(source)


def read_handoff(file: Path):
    # A new assistant may have only a downloaded page. Discard all markup
    # and previous comparisons, retaining the matching current plan and votes.
    source = read(file)
    packet = data_block(source, "packet")
    require(isinstance(packet, dict) and "plan" in packet, "Missing Tato proposal.")
    plan = packet["plan"]
    validate_plan(plan)
    feedback = data_block(source, "feedback")
    validate_feedback(feedback, plan)
    return {"plan": plan, "feedback": feedback}
