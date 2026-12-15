"""Check Tato's public site, then optionally copy just its files into a separate Pages clone."""

import argparse
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import shutil
import subprocess
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "website"
URL = "https://gustavof1.github.io/tato-engine/"
REMOTE = "https://github.com/Gustavof1/tato-engine.git"
PAGES = {"index.html": "", "guide/index.html": "guide/",
         "pt-br/index.html": "pt-br/", "pt-br/guia/index.html": "pt-br/guia/"}
# Nothing from engine sources, project data, ignored files or the private Git
# history should be sent to the public repository. Review each addition here.
FILES = {
    *PAGES, "404.html", "README.md", ".nojekyll", "sitemap.xml",
    "assets/site.css", "assets/site.js", "assets/jump.js",
    *(f"assets/fonts/{family}{extension}" for family in ("jersey-10", "dm-sans")
      for extension in (".woff2", "-OFL.txt")),
    *(f"assets/img/{name}.svg" for name in
      ("tato", "hero", "coin", "flag", "spark", "boots", "disk", "world", "sound")),
    *(f"assets/img/{name}.webp" for name in ("coast", "island", "blocks", "finished", "review")),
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
            check("alt" in data, f"{self.name} needs an alternative for {data['src']}")
        if tag in {"link", "img", "script", "a"}:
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
    docs = {URL + path: Page(name) for name, path in PAGES.items()}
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
                check(tag == "a" and location.startswith("https://github.com/Gustavof1/tato-engine/"),
                      f"Unexpected external resource {target}")
                continue
            check(location in docs or location[len(URL):] in FILES, f"Broken link in {page.name} to {target}")
            if ref.fragment:
                check(location in docs and ref.fragment in docs[location].ids, f"Missing anchor {target}")
    print(f"Checked {len(FILES)} public files, {len(PAGES)} canonical pages and all internal HTML references.")


def export(target):
    # The empty output case supports a local preview. Updates require a
    # separate, clean HTTPS clone of the public website.
    target = Path(os.path.abspath(target))
    check(target.resolve() == target and not target.is_relative_to(ROOT), "Choose a path outside the engine.")
    if target.exists() and any(target.iterdir()):
        check((target / ".git").is_dir(), "Expected the public repository or a new directory.")

        def git(*args):
            return subprocess.check_output(["git", *args], cwd=target, encoding="utf-8").strip()

        check(git("remote", "get-url", "origin") == REMOTE, "Wrong destination repository.")
        check(not git("status", "--porcelain"), "The website clone already has changes.")
    for name in sorted(FILES):
        path = target / name
        check(path.resolve() == path and not path.is_symlink(), f"Unexpected destination for {name}")
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SITE / name, path)
    print(f"Copied website to {target}. Review the public diff before publishing.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", type=Path, help="an empty directory or a clean public Pages clone")
    args = parser.parse_args()
    try:
        verify()
        if args.export:
            export(args.export)
    except (KeyError, OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
