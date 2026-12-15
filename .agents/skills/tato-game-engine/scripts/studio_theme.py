"""Turn the player's visual direction into a portable cover and legible controls."""

from html import escape

HEADINGS = {
    "serif": 'Georgia, "Times New Roman", serif',
    "rounded": 'ui-rounded, "Arial Rounded MT Bold", "Trebuchet MS", sans-serif',
    "mono": '"Cascadia Mono", Consolas, monospace',
    "sans": '"Segoe UI", system-ui, sans-serif',
}


def rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def blend(color, target, amount):
    return "#" + "".join(f"{round((1 - amount) * a + amount * b):02x}"
                         for a, b in zip(rgb(color), rgb(target)))


def contrast_ink(color):
    # Pick black or white after linearizing sRGB. This keeps the title and
    # action labels readable even on pale pastels or very dark user colors.
    def linear(byte):
        value = byte / 255
        return value / 12.92 if value <= .04045 else ((value + .055) / 1.055) ** 2.4

    luminance = sum(linear(c) * weight for c, weight in zip(rgb(color), (.2126, .7152, .0722)))
    return "#000000" if luminance > .179 else "#ffffff"


def artwork(theme, title):
    """Use a bounded drawing on a 200 by 100 canvas, or a game-specific seal."""
    paths = theme.get("art")
    if paths:
        content = "".join(f'<path fill="{path["fill"]}" d="{path["d"]}"/>' for path in paths)
    else:
        mark = escape(theme.get("symbol", title.strip()[:1]))
        color = theme["accent"]
        ink = contrast_ink(color)
        content = (f'<g fill="{color}"><circle cx="100" cy="50" r="36"/>'
                   f'<circle cx="100" cy="50" r="41" fill="none" stroke="{color}"/>'
                   '<path d="M31 48l11-3 4-12 3 12 11 3-11 3-3 12-4-12zM142 48l11-3 4-12 3 12 11 3-11 3-3 12-4-12z"/></g>'
                   f'<text x="100" y="51" dominant-baseline="central" text-anchor="middle" '
                   f'font-weight="bold" fill="{ink}" font-size="{min(38, 64 // len(mark))}">{mark}</text>')
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 100" aria-hidden="true">' + content + '</svg>'


def styles(theme):
    # Only validated colors and a fixed font list enter the stylesheet.
    bg, accent = theme["backdrop"], theme["accent"]
    ink = contrast_ink(bg)
    accent_ink = contrast_ink(accent)
    heading = HEADINGS[theme["type"]]
    return f"""
:root {{
  --accent:{accent}; --ink:{blend(bg, '#101423', .83)}; --red:{blend(accent, '#101423', .69)};
  --tint:{blend(accent, '#ffffff', .87)}; --wash:{blend(bg, '#ffffff', .955)};
}}
.pitch {{ background:{bg}; color:{ink} }}
.pitch p, .pitch .overline, .pitch p button {{ color:{ink} }}
.pitch .overline {{ flex-wrap:wrap; overflow-wrap:anywhere }}
.overline i {{ background:currentColor; opacity:.45 }}
.dot {{ background:var(--accent); box-shadow:0 0 0 1px {ink} }}
.pitch h1, .proposal h2, .summary-heading h1, .sky text {{ font-family:{heading}; letter-spacing:-.025em }}
.accent, .accent:hover {{ background:var(--accent); color:{accent_ink}; border:1px solid var(--red) }}
.accent:hover {{ box-shadow:0 0 0 2px var(--red) }}
.topic-kicker {{ color:var(--red) }}
.beats>span .i {{ color:var(--red) }}
.topic-kicker span, .iteration, .quote {{ background:var(--tint); border-color:var(--red) }}
.nav-item[aria-current="page"]>.i {{ color:var(--red) }}
.marker.updated, .nav-item[aria-current="page"] .marker {{ border-color:var(--red) }}
progress::-webkit-progress-value {{ background:var(--red) }}
progress::-moz-progress-bar {{ background:var(--red) }}
"""
