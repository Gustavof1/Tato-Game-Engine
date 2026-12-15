# Tato website

[Website](https://gustavof1.github.io/tato-engine/) ·
[Português](https://gustavof1.github.io/tato-engine/pt-br/) ·
[Public site repository](https://github.com/Gustavof1/tato-engine)

Edit the static files in `website/` in the private engine repository.
The public Pages repository contains only the selected website files. This
keeps the engine and its Git history private while allowing public search.
GitHub Pages serves the root of the public `main` branch over HTTPS.
The engine's game starter omits the site through `.gitattributes`.

## Update the site

- The English pages are `index.html` and `guide/index.html`. Update their
  Brazilian Portuguese counterparts in `pt-br/` and `pt-br/guia/` together.
  The scripts and styles in `assets/` are shared. Use relative resource
  paths so the site works under `/tato-engine/`.
- `assets/jump.js` is a browser demonstration of the playtest workflow.
  Tato's desktop engine runs separately. Keep the same movement rules for
  both views of the jump. Sound starts off.
- `assets/site.js` prepares a prompt locally. Keep player text out of
  network requests, URLs and public issues. GitHub access requests are
  public and require only a GitHub username. Publishing an issue does
  not grant repository access.
- Keep the canonical URL, English and Portuguese alternate links, title,
  description, image and structured data consistent with each page.
  Add new public files explicitly to `FILES` in `tools/website.py` and new
  indexable pages to `PAGES` and the [sitemap](https://gustavof1.github.io/tato-engine/sitemap.xml).
  [Google's localized page guidance](https://developers.google.com/search/docs/specialty/international/localized-versions)
  explains the reciprocal language links. A sitemap can be submitted from
  the verified property in [Search Console](https://search.google.com/search-console).
  Search engines decide whether and when to index a page.

## Test and publish

Run `python tools/website.py` from the private repository with Python 3.10+.
The check validates the public file list, internal links, page titles,
metadata, language pairs, structured data and sitemap. Use
`python -m http.server 8000 --bind 127.0.0.1 --directory website` for
a local preview.

The optional browser checks use the Playwright Node package and installed
Chrome or Edge. Set `NODE_PATH` to a separate test dependency directory if
needed. Use `TATO_BROWSER=msedge` for Edge. The default test starts a local
server under the Pages path for the duration of the check.

```sh
node tests/site_browser.cjs
```

Commit the reviewed source changes in the engine repository. To update
the public site, use a **separate, clean** clone of its repository. Clone
only once and pull the latest public branch before subsequent exports.

```sh
git clone https://github.com/Gustavof1/tato-engine.git ../tato-engine
python tools/website.py --export ../tato-engine
git -C ../tato-engine status --short
git -C ../tato-engine diff
```

Review new files too. The exporter leaves older files in place, so check
for any retired pages that need redirects. Stage only the public changes in
that clone. Commit, push its `main` branch, then verify the new Pages build.

```sh
node tests/site_browser.cjs --live
```

Confirm that the live demo and guide work in both languages, the sitemap
loads, the social images match the current site and error pages return 404.
The engine repository should remain private.

## Credits

The website uses locally served [Jersey 10](https://fonts.google.com/specimen/Jersey+10)
and [DM Sans](https://fonts.google.com/specimen/DM+Sans). Their SIL Open Font
Licenses ship in `website/assets/fonts/`. The coast and island were generated
for Tato with OpenAI image generation. The pixel mascot and icons are original
SVG drawings. The review screenshots use fictional pitches. Keep real player
reviews and project files out of the public website.
