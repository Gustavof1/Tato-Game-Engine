# Tato website

[English](https://gustavof1.github.io/Tato-Game-Engine/) ·
[Português](https://gustavof1.github.io/Tato-Game-Engine/pt-br/) ·
[Repository](https://github.com/Gustavof1/Tato-Game-Engine)

The engine and website share one repository. Edit [website/](../website/)
on `main`. GitHub Pages serves the root of `gh-pages` over HTTPS. Only
the reviewed static files go there. The game starter skips marketing files
through [archive rules](../.gitattributes).

## Update the site

- Edit `index.html` and `guide/index.html` with their Brazilian Portuguese
  counterparts in `pt-br/` and `pt-br/guia/`. Keep paths relative for
  deployments under `/Tato-Game-Engine/`.
- The six gallery illustrations show **possible art directions**. Pair
  each with a current, unmodified frame from its [starter](KITS.md).
- For each playable game, capture the same replay in all three looks.
  Use silent 960 × 540 clips at 30 fps with identical timing and framing
  across looks. Sunwake uses 162 frames (5.4 s) and Skyspool uses 150
  frames (5 s). Export WebP posters from the same frame in each set.
  Switch looks while paused and playing. Test the stills with reduced
  motion enabled. Keep the source game outside the engine checkout.
  Keep real player designs and game content out of these files. See
  [art and type credits](../website/README.md#art-and-type).
- `assets/site.js` prepares a prompt in the browser. Keep player text out
  of network requests, URLs and public issues.
- Change tool suggestions in `tools/recommend.py` and regenerate the
  public catalog with `python tools/website.py --routes`. Check example
  English and Portuguese pitches in both the CLI and the prompt maker.
- Keep canonical URLs, alternate languages, social images, descriptions and
  structured data consistent. Register new files in `FILES` and indexable
  pages in `PAGES` in [the validator](../tools/website.py) and update the
  [sitemap](https://gustavof1.github.io/Tato-Game-Engine/sitemap.xml).
  [Google’s localized page guidance](https://developers.google.com/search/docs/specialty/international/localized-versions)
  explains reciprocal language links. A verified owner can submit the
  sitemap through [Search Console](https://search.google.com/search-console).
  Indexing and ranking are up to each search engine.

## Update Sunwake or Skyspool

Both games stay outside the engine starter. The page loads one game at
a time on demand. They share the WebAssembly runtime and player under
`website/skyspool/`. Use a local HTTP server for the frame and downloads.

1. Extract [Sunwake](../website/sunwake/Sunwake.zip) or
   [Skyspool](../website/skyspool/Skyspool.zip) separately. Follow
   `SUNWAKE.md` or `SKYSPOOL.md` in the archive. Work in the new game
   and run `python tools/tato.py preview --test` there.
2. In the engine checkout run `python tools/showcase.py "../MySkyspool" "../MySunwake"`.
   To update one game, pass only its project directory.
   The [exporter](../tools/showcase.py) includes only approved game files,
   replays, notices and the engine runtime. Review changes to those lists.
   Publish the ZIP, byte offsets, notices and runtime together.
3. Run `node tests/skyspool_browser.cjs` with Playwright and a WebGL 2
   browser. Test `#sunwake` and `#skyspool`. Check steering, rolls, jumps,
   changing looks in midair, retry, scoring, pause, audio, touch input,
   the prompt handoff and the animated tool illustrations.
   Repeat with `--live` after deployment.

## Test locally

Use Python 3.10+ from the repository root. Open the [local preview](http://127.0.0.1:8000/)
after starting the server.

```sh
python tools/website.py
python -m http.server 8000 --bind 127.0.0.1 --directory website
```

The optional browser checks need the Node.js `playwright` package and
Chrome, or Edge with `TATO_BROWSER=msedge`. For the matching Playwright
builds use `TATO_BROWSER=firefox` or `TATO_BROWSER=webkit` after
`npx playwright install firefox webkit` in the test environment.
Set `NODE_PATH` to your test dependency folder if needed.
The test starts its own local server under
the Pages path and checks both languages on desktop and mobile layouts.

```sh
node tests/site_browser.cjs
```

Use `node tests/site_browser.cjs --social` to regenerate both sharing
images from the actual header. For the six starter frames, build the
[desktop launcher](BUILD.md) first. With the Node.js `sharp` package
available and a working graphics display, run
`python tools/website.py --capture-kits`. This renders each scene at
tick 24 in a temporary project and encodes a lossless WebP.
Review the images before committing.

## Publish a website change

Commit the reviewed source on `main`. Use a separate checkout of the
**same** repository for publishing. Clone once, then pull before later
exports. Configure [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
to deploy from the `gh-pages` branch at `/`.

```sh
git clone --single-branch --branch gh-pages https://github.com/Gustavof1/Tato-Game-Engine.git ../tato-pages
git -C ../tato-pages pull --ff-only
python tools/website.py --export ../tato-pages
git -C ../tato-pages status --short
git -C ../tato-pages diff
```

The exporter checks the destination and refuses to overwrite a dirty
checkout or remove retired pages. Review any old paths and redirects
first. Stage the reviewed files in that checkout, commit and push the
`gh-pages` branch. Once Pages finishes publishing, run the live check.

```sh
node tests/site_browser.cjs --live
```

Check both guides, the sitemap, language switches and sharing images.
Verify that a missing URL returns the custom 404 page.
