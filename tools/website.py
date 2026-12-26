"""Check Tato's website and export static files for this repository's gh-pages branch."""

import argparse
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[1]
if not __package__:
    sys.path.insert(0, str(ROOT))

from tools.build import DEFAULT_JOBS, ToolError, development
from tools.kits import KITS, files
from tools.playtest import report
from tools.showcase import verify as verify_demo

SITE = ROOT / "website"
URL = "https://gustavof1.github.io/Tato-Game-Engine/"
REPO = "https://github.com/Gustavof1/Tato-Game-Engine"
REMOTE = REPO + ".git"
PAGES = {"index.html": "", "guide/index.html": "guide/",
         "pt-br/index.html": "pt-br/", "pt-br/guia/index.html": "pt-br/guia/"}
# The deployment branch contains only public static files. Adding a page,
# illustration or font requires listing it here alongside its source.
FILES = {
    *PAGES, "404.html", "README.md", ".nojekyll", "sitemap.xml",
    "assets/site.css", "assets/site.js", "assets/arcade.css", "assets/arcade.js", "assets/workbench.js",
    "assets/sounds.js",
    *(f"skyspool/{name}" for name in ("player.html", "host.js", "portable.js", "portable.wasm",
                                      "credits.txt", "Skyspool.zip", "files.json")),
    *(f"sunwake/{name}" for name in ("credits.txt", "Sunwake.zip", "files.json")),
    *(f"assets/img/leap-{mode}.{ext}" for mode in ("moon", "sunset", "blocks") for ext in ("mp4", "webp")),
    *(f"assets/img/flight-{mode}.{ext}" for mode in ("pro", "low", "blocks") for ext in ("mp4", "webp")),
    *(f"assets/fonts/{family}{extension}" for family in ("jersey-10", "dm-sans", "lilita-one")
      for extension in (".woff2", "-OFL.txt")),
    *(f"assets/img/{name}.svg" for name in
      ("tato", "hero", "spark", "boots", "disk", "world", "sound")),
    *(f"assets/img/{name}.webp" for name in ("coast-3d", "coast-3d-sm", "review")),
    *(f"assets/img/{name}{size}.webp" for name in KITS for size in ("", "-sm")),
    *(f"assets/img/kit-{name}.webp" for name in KITS),
    "assets/img/social.png", "assets/img/social-pt.png", "assets/img/review-pt.webp",
}


def check(ok, message):
    if not ok:
        raise ValueError(message)


class Page(HTMLParser):
    def __init__(self, name):
        super().__init__()
        self.name = name
        self.ids = set()
        self.tags = []
        self.references = []
        self.meta = {}
        self.alternates = {}
        self.canonical = ""
        self.schema = []
        self.reading = False
        self.feed((SITE / name).read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        self.tags.append(tag)
        if "id" in data:
            check(data["id"] not in self.ids, f"{self.name} has a duplicate ID {data['id']}")
            self.ids.add(data["id"])
        if tag == "link" and data.get("rel") == "canonical":
            self.canonical = data["href"]
        if tag == "link" and data.get("rel") == "alternate":
            self.alternates[data["hreflang"]] = data["href"]
        if tag == "meta":
            self.meta[data.get("name") or data.get("property")] = data.get("content")
        if tag == "script" and data.get("type") == "application/ld+json":
            self.reading = True
        if tag == "img":
            check("alt" in data, f"{self.name} needs alternative text on each image")
            for src in data.get("srcset", "").split(","):
                if src.strip():
                    self.references.append(("srcset", src.split()[0]))
        if "data-preview" in data:
            self.references.append(("preview", data["data-preview"]))
        if "data-player" in data:
            self.references.append(("player", data["data-player"]))
        if tag == "video":
            check(data.get("poster"), f"{self.name} needs a poster for reduced motion")
            self.references.append(("poster", data["poster"]))
        if tag in {"link", "img", "script", "a", "video", "source"}:
            target = data.get("href") or data.get("src")
            if target:
                self.references.append((tag, target))

    def handle_data(self, data):
        if self.reading:
            self.schema.append(json.loads(data))

    def handle_endtag(self, tag):
        if tag == "script":
            self.reading = False


def verify():
    for name in sorted(FILES):
        file = SITE / name
        check(file.is_file() and file.resolve() == file, f"Missing or redirected website file {name}")
    verify_demo()
    docs = {URL + path: Page(name) for name, path in PAGES.items()}
    for path in ("", "pt-br/"):
        home = docs[URL + path]
        check({"styles", "prototype", "choose", "maker", "play", "cut", "remix", "workbench",
               "sunwake", "skyspool"} <= home.ids, f"Missing game selector, gallery or prompt in {home.name}")
        check([Path(url).name for tag, url in home.references if tag == "player"] == ["player.html"],
              f"Expected the shared Tato player in {home.name}")
        captures = [url for kind, url in home.references if kind == "preview"]
        check(sorted(Path(url).name for url in captures) == sorted(f"kit-{kit}.webp" for kit in KITS),
              f"Check the starter images in {home.name}")
        app = home.schema[0]["@graph"][1]
        check(app["codeRepository"] == REPO and app["license"] == REPO + "/blob/main/LICENSE",
              f"Check the source and license in {home.name}")
    entries = ElementTree.parse(SITE / "sitemap.xml").findall(".//{*}loc")
    check(sorted(e.text for e in entries) == sorted(docs), "Canonical pages and sitemap disagree.")
    for url, page in docs.items():
        check(page.canonical == url, f"Wrong canonical URL in {page.name}")
        check(page.tags.count("title") == page.tags.count("h1") == 1, f"Expected one title and h1 in {page.name}")
        check(page.meta.get("description") and "noindex" not in page.meta.get("robots", ""), page.name)
        social = "social-pt.png" if page.name.startswith("pt-br/") else "social.png"
        check(page.meta.get("og:url") == url and page.meta.get("og:image") == URL + "assets/img/" + social,
              f"Wrong sharing data in {page.name}")
        check(set(page.alternates) == {"en", "pt-BR", "x-default"} and url in page.alternates.values(),
              f"Missing language links in {page.name}")
        for alternate in page.alternates.values():
            check(alternate in docs and docs[alternate].alternates == page.alternates,
                  f"Non-reciprocal language link {alternate}")
        check(page.schema and page.schema[0].get("@context") == "https://schema.org", page.name)
    docs[URL + "404.html"] = Page("404.html")
    for url, page in docs.items():
        for tag, target in page.references:
            ref = urlsplit(urljoin(url, target))
            location = ref._replace(fragment="", query="").geturl()
            if not location.startswith(URL):
                check(tag == "a" and (location == REPO or location.startswith(REPO + "/")),
                      f"Unexpected external resource {target}")
                continue
            check(location in docs or location[len(URL):] in FILES, f"Broken link in {page.name} to {target}")
            if ref.fragment:
                check(location in docs and ref.fragment in docs[location].ids, f"Missing anchor {target}")
    print(f"Checked {len(FILES)} public files, {len(PAGES)} canonical pages and all internal HTML references.")


def capture_kits():
    """Render the actual starter scenes in isolation, including the current HUD."""
    exe = development(DEFAULT_JOBS, no_build=True)
    with TemporaryDirectory() as directory:
        temp = Path(directory).resolve()
        shutil.copytree(ROOT / "shaders", temp / "shaders")
        shutil.copytree(ROOT / "assets/scripts/tato", temp / "assets/scripts/tato")
        for kit in KITS:
            for name, text in files(ROOT, kit).items():
                path = temp / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            result = report(temp, exe, "--capture", "assets/scene.json", "24")
            check((result["width"], result["height"]) == (1280, 720), f"Wrong capture size for {kit}")
            # Only convert format. Preserve all rendered pixels.
            subprocess.run(["node", "-e",
                            "require('sharp')(process.argv[1]).webp({lossless:true}).toFile(process.argv[2])",
                            str(temp / "out/preview.png"), str(temp / f"kit-{kit}.webp")], cwd=ROOT, check=True)
        for kit in KITS:
            name = f"kit-{kit}.webp"
            shutil.copyfile(temp / name, SITE / "assets/img" / name)
        print(f"Captured {len(KITS)} starter scenes at tick 24.")


def export(target):
    # The empty output case supports a local preview. Updates require a
    # separate, clean checkout of the same repository’s deployment branch.
    target = Path(os.path.abspath(target))
    check(target.resolve() == target and not target.is_relative_to(ROOT), "Choose a path outside the engine.")
    if target.exists() and any(target.iterdir()):
        check((target / ".git").is_dir(), "Expected a gh-pages clone or a new directory.")

        def git(*args):
            return subprocess.check_output(["git", *args], cwd=target, encoding="utf-8").strip()

        check(git("remote", "get-url", "origin") == REMOTE, "Wrong destination repository.")
        check(git("branch", "--show-current") == "gh-pages", "Expected the gh-pages branch.")
        check(not git("status", "--porcelain"), "The website clone already has changes.")
        extra = set(git("ls-files").splitlines()) - FILES
        check(not extra, f"Review and retire old website paths first: {sorted(extra)}")
    for name in sorted(FILES):
        path = target / name
        check(path.resolve() == path and not path.is_symlink(), f"Unexpected destination for {name}")
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SITE / name, path)
    print(f"Copied website to {target}. Review the public diff before publishing.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", type=Path, help="an empty directory or a clean gh-pages clone")
    parser.add_argument("--capture-kits", action="store_true", help="refresh gallery shots with the desktop build and sharp")
    args = parser.parse_args()
    try:
        if args.capture_kits:
            capture_kits()
        verify()
        if args.export:
            export(args.export)
    except (KeyError, OSError, ValueError, ToolError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
