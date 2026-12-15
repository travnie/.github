#!/usr/bin/env python3
"""Build brand badges (icon tile + label) and README snippets.

Icons: @lobehub/icons-static-svg (MIT). Usage:
  npm pack @lobehub/icons-static-svg@1.101.0 && tar xzf lobehub-icons-static-svg-1.101.0.tgz
  python3 assets/badges/build.py   # from the dir holding package/icons
Needs Pillow + a bold font for label widths (DejaVu Sans/Verdana; BADGE_FONT to override).

Style mirrors docs7.svg (hand-made, not generated). Add a badge = add a BADGES row.

Ecosystem and selfh.st example badges are snapshots of the live hub catalogue.
Edit their sources in trvny/trvny, deploy, then rerun. Live counters/status stay links.
--offline: skip the live service, reuse eco.json (last snapshot manifest).
"""
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import ImageFont

HERE = Path(__file__).resolve().parent
RAW = "https://raw.githubusercontent.com/travnie/.github/main/assets/badges"
CDN = "https://cdn.jsdelivr.net/gh/travnie/.github@main/assets/badges"
# Label width metrics only (render uses Verdana). Override: BADGE_FONT=/path/to/bold.ttf
FONTS = [
    os.environ.get("BADGE_FONT", ""),
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",  # Debian/Ubuntu
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf",  # Fedora
    "/Library/Fonts/Verdana Bold.ttf",  # macOS
    "C:/Windows/Fonts/verdanab.ttf",  # Windows
    "DejaVuSans-Bold.ttf",  # Pillow font search path
]
H, TILE, PAD = 28, 34, 12

# group, slug, label, lobe icon, link, gradient start, gradient end, extra
# extra: ink = colour for mono icons, tile = tile bg, text = label colour
BADGES = [
    ("Infra", "cloudflare", "Cloudflare", "cloudflare-color", "https://www.cloudflare.com", "#f6821f", "#c85a08", {}),
    ("Infra", "workers-ai", "Workers AI", "workersai-color", "https://developers.cloudflare.com/workers-ai/", "#f38020", "#a8420a", {}),
    ("Infra", "mcp", "MCP", "mcp", "https://modelcontextprotocol.io", "#33302c", "#0b0b0b", {"ink": "#111111"}),
    ("Infra", "github", "GitHub", "github", "https://github.com", "#2d333b", "#0d1117", {"ink": "#0d1117"}),
    ("Infra", "copilot", "GitHub Copilot", "githubcopilot", "https://github.com/features/copilot", "#8957e5", "#5a32a3", {"ink": "#6e40c9"}),
    ("Infra", "brave", "Brave", "brave-color", "https://brave.com/", "#e54b00", "#a92d00", {}),
    ("Infra", "ai-studio", "Google AI Studio", "aistudio", "https://aistudio.google.com/", "#4285f4", "#1a5fd0", {'ink': '#1a73e8'}),
    ("Infra", "google-cloud", "Google Cloud", "googlecloud-color", "https://cloud.google.com/", "#4285f4", "#185abc", {}),
    ("Infra", "meta", "Meta", "meta-color", "https://www.meta.com/", "#0875df", "#0046a8", {}),
    ("Infra", "nvidia", "NVIDIA", "nvidia-color", "https://www.nvidia.com/", "#76b900", "#a3d335", {'text': '#122000'}),
    ("Infra", "microsoft", "Microsoft", "microsoft-color", "https://www.microsoft.com/", "#0078d4", "#004578", {}),
    ("Infra", "tencent", "Tencent", "tencent-color", "https://www.tencent.com/", "#0052d9", "#00348b", {}),
    ("Infra", "vercel", "Vercel", "vercel", "https://vercel.com/", "#333333", "#000000", {}),
    ("Infra", "alibaba", "Alibaba", "alibaba-color", "https://www.alibabagroup.com/", "#e85a00", "#a83a00", {}),
    ("Infra", "antigravity", "Antigravity", "antigravity-color", "https://antigravity.google/", "#375fcf", "#6751b5", {}),
    ("Infra", "gemini-cli", "Gemini CLI", "geminicli-color", "https://geminicli.com/", "#207cfe", "#7456b5", {}),
    ("Infra", "kilo-code", "Kilo Code", "kilocode", "https://kilo.ai/", "#f4e34d", "#e1bf24", {'ink': '#171717', 'text': '#171717'}),
    ("Routers", "openrouter", "OpenRouter", "openrouter", "https://openrouter.ai", "#6467f2", "#3b3cb8", {"ink": "#4f50d6"}),
    ("Routers", "aihubmix", "AiHubMix", "aihubmix-color", "https://aihubmix.com", "#2f8bff", "#0057c8", {}),
    ("Routers", "groq", "Groq", "groq", "https://groq.com", "#f55036", "#c2321c", {"ink": "#f55036"}),
    ("Routers", "huggingface", "Hugging Face", "huggingface-color", "https://huggingface.co", "#ffd21e", "#ff9d00", {"text": "#2a1a00"}),
    ("Routers", "ollama", "Ollama", "ollama", "https://ollama.com", "#3a3a3a", "#111111", {"ink": "#111111"}),
    ("Routers", "venice", "Venice", "venice-color", "https://venice.ai/", "#d45028", "#973817", {}),
    ("Models", "claude", "Claude", "claude-color", "https://claude.ai", "#d97757", "#ae5131", {}),
    ("Models", "claude-code", "Claude Code", "claudecode-color", "https://claude.com/product/claude-code", "#d97757", "#8f3f22", {}),
    ("Models", "anthropic", "Anthropic", "anthropic", "https://www.anthropic.com", "#3d3a33", "#141413", {"ink": "#141413", "tile": "#f0eee6"}),
    ("Models", "gpt", "GPT", "openai", "https://chatgpt.com", "#10a37f", "#0a7559", {"ink": "#0a7559"}),
    ("Models", "openai", "OpenAI", "openai", "https://openai.com", "#2e2e2e", "#0d0d0d", {"ink": "#0d0d0d"}),
    ("Models", "codex", "Codex", "codex-color", "https://openai.com/codex/", "#2e2e2e", "#0d0d0d", {}),
    ("Models", "gemini", "Gemini", "gemini-color", "https://gemini.google.com", "#4285f4", "#8e63d2", {}),
    ("Models", "google", "Google", "google-color", "https://ai.google.dev", "#4285f4", "#1a5fd0", {}),
    ("Models", "deepseek", "DeepSeek", "deepseek-color", "https://www.deepseek.com", "#4d6bfe", "#2b48d4", {}),
    ("Models", "qwen", "Qwen", "qwen-color", "https://qwen.ai", "#615ced", "#3d36c4", {}),
    ("Models", "kimi", "Kimi", "kimi-color", "https://www.kimi.com", "#1783ff", "#0a55c9", {}),
    ("Models", "glm", "GLM", "zai", "https://z.ai", "#3a3a3a", "#111111", {"ink": "#111111"}),
    ("Models", "grok", "Grok", "grok", "https://grok.com", "#3a3a3a", "#000000", {"ink": "#000000"}),
    ("Models", "mistral", "Mistral", "mistral-color", "https://mistral.ai", "#fa520f", "#c73e00", {}),
    ("Models", "nous-research", "Nous Research", "nousresearch", "https://nousresearch.com/", "#423c53", "#24202d", {'ink': '#423c53'}),
    ("Models", "deep-mind", "Google DeepMind", "deepmind-color", "https://deepmind.google/", "#4285f4", "#2059b2", {}),
    ("Models", "grok-bot", "Grok Bot", "grokbot", "https://grok.com/", "#3a3a3a", "#000000", {}),
    ("Models", "meta-ai", "Meta AI", "metaai-color", "https://www.meta.ai/", "#8245e8", "#5042ff", {}),
    ("Models", "gemma", "Gemma", "gemma-color", "https://ai.google.dev/gemma", "#446eff", "#2e77d5", {}),
    ('Models', 'nano-banana', 'Nano Banana', 'nanobanana-color', 'https://gemini.google/overview/image-generation/', '#f9c23c', '#eaa827', {'text': '#342400'}),
    ('Models', 'xiaomi-mi-mo', 'Xiaomi MiMo', 'xiaomimimo', 'https://mimo.mi.com/', '#e95500', '#a93400', {'ink': '#e95500'}),
    ('Models', 'hunyuan', 'Hunyuan', 'hunyuan-color', 'https://hunyuan.tencent.com/', '#0055e9', '#003b9f', {}),
    ('Models', 'poolside', 'Poolside', 'poolside-color', 'https://poolside.ai/', '#4137ff', '#29229f', {}),
    ('Models', 'muse', 'Muse', 'muse-color', 'https://www.meta.ai/', '#0866df', '#0040dc', {}),
    ('Models', 'minimax', 'MiniMax', 'minimax-color', 'https://www.minimax.io/', '#d51c70', '#bd3929', {}),
    ('Models', 'ling', 'Ling', 'ling-color', 'https://www.inclusionai.com/', '#144dff', '#1035a9', {}),
    ('Models', 'liquid', 'Liquid AI', 'liquid', 'https://www.liquid.ai/', '#373737', '#111111', {}),
    ('Models', 'dots-studio', 'Dots Studio', 'dotsstudio', 'https://studio.dots.ai/', '#373737', '#141414', {}),
]
# hand-made badges kept as-is, listed in README only
EXTRA = [
    ("Infra", "docs7", "Docs7", "https://travnie.docs7.io/"),
    ("Licenses", "mit", "MIT", "https://spdx.org/licenses/MIT"),
    ("Licenses", "isc", "ISC", "https://spdx.org/licenses/ISC"),
    ("Licenses", "mpl-2.0", "MPL-2.0", "https://spdx.org/licenses/MPL-2.0"),
    ("Licenses", "eupl-1.2", "EUPL-1.2", "https://spdx.org/licenses/EUPL-1.2"),
]

LIVE = "https://bartek.travny.workers.dev"
ECO_GROUPS = ["Brand", "Apps", "Workshop", "Bots", "Reviewers", "Mistral models", "Self-hosted"]
ECO_LINKS = {
    'mistral-7b': 'https://docs.mistral.ai/models',
    'codestral': 'https://docs.mistral.ai/models/codestral',
    'devstral': 'https://docs.mistral.ai/models/devstral',
    'magistral': 'https://docs.mistral.ai/models',
    'mistral-small': 'https://docs.mistral.ai/models/mistral-small',
    'mistral-medium': 'https://docs.mistral.ai/models/mistral-medium',
    'mistral-large-4': 'https://docs.mistral.ai/models/mistral-large',

    "twojstar": "https://github.com/travnie",
    "papiesz": "https://bartek.travny.workers.dev/papagenerator/",
    "papagenerator": "https://bartek.travny.workers.dev/papagenerator/",
    "feedseek": "https://trvny.github.io/feedseek/",
    "kanarek": "https://github.com/travnie/kanarek",
    "autka": "https://github.com/travnie/Autka",
    "tvpi": "https://bartek.travny.workers.dev/tv/",
    "aistee": "https://github.com/travnie/aistee",
    "benches": "https://github.com/travnie/twojstar",
    "codebench": "https://codebench.travny.workers.dev/",
    "streambench": "https://streambench.travny.workers.dev/",
    "docbench": "https://docbench.travny.workers.dev/",
    "spacemolt": "https://github.com/travnie/twojstar",
}
# live-only routes -> link target; anything else in the catalogue's Live group links to /badges/
LIVE_LINKS = {
    "feedseek/feeds": "https://trvny.github.io/feedseek/",
    "tvpi/channels": "https://bartek.travny.workers.dev/tv/",
    "status/kanarek": "https://kanarek.travny.workers.dev/health",
    "status/tvpi": "https://bartek.travny.workers.dev/tv/",
    "status/feedseek": "https://trvny.github.io/feedseek/",
    "status/docbench": "https://docbench.travny.workers.dev/",
}
MARKS = ["twojstar", "papiesz", "kanarek", "autka", "tvpi"]  # bare logos, 128px; keep in sync with eco.js MARKS
ICONS = Path("package/icons")  # unpacked @lobehub/icons-static-svg; fixed, not argv (CodeQL py/path-injection)
DRAWING = re.compile(r"<(?:path|polygon|circle|ellipse|rect|g)\b")
MANIFEST = HERE / "eco.json"  # last snapshot: eco rows + live rows; drives stale cleanup and --offline
SAFE_SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,40}")
UNSAFE_SVG = re.compile(r"<script|<foreignObject|\son\w+\s*=|(?:href\s*=|url\()\s*(?:[\"'](?!#)|(?![\"'#]))", re.I)
EMBEDDED_WEBP = re.compile(r'\shref="data:image/webp;base64,[A-Za-z0-9+/]+={0,2}"')


def load_font():
    """First loadable bold font -> (font, width scale vs Verdana Bold)."""
    for path in filter(None, FONTS):
        try:
            return ImageFont.truetype(path, 11), 1.0 if "verdana" in path.lower() else 1.07
        except OSError:
            continue
    sys.exit("no bold font for label metrics; set BADGE_FONT=/path/to/DejaVuSans-Bold.ttf or Verdana Bold")


def icon_body(path: Path, slug: str, ink: str) -> tuple[str, str]:
    src = path.read_text()
    m = re.match(r"\s*<svg([^>]*)>(.*)</svg>\s*$", src, re.S)
    attrs, body = m.group(1), m.group(2)
    body = re.sub(r"<title>.*?</title>", "", body, flags=re.S)
    body = re.sub(r'id="([^"]+)"', rf'id="{slug}-\1"', body)
    body = re.sub(r"url\(#([^)]+)\)", rf"url(#{slug}-\1)", body)
    body = re.sub(r'href="#([^"]+)"', rf'href="#{slug}-\1"', body)
    body = body.replace("></path>", "/>").replace("currentColor", ink)
    keep = ""
    if 'fill="currentColor"' in attrs:
        keep += f' fill="{ink}"'
    if 'fill-rule="evenodd"' in attrs:
        keep += ' fill-rule="evenodd"'
    return keep, body


def badge(slug, label, icon, c1, c2, ex, icons: Path, font, scale) -> str:
    ink, tile, text = ex.get("ink", "#111111"), ex.get("tile", "#f8fafc"), ex.get("text", "#fff")
    tw = font.getlength(label) * scale  # Verdana runs ~7% wider than DejaVu
    lw = round(tw + 2 * PAD)
    w = TILE + lw
    keep, body = icon_body(icons / f"{icon}.svg", slug, ink)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{H}" viewBox="0 0 {w} {H}" role="img" aria-label="{label}">
  <title>{label}</title>
  <defs>
    <linearGradient id="{slug}-g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{c1}"/>
      <stop offset="1" stop-color="{c2}"/>
    </linearGradient>
    <linearGradient id="{slug}-shine" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#ffffff" stop-opacity=".14"/>
      <stop offset=".55" stop-color="#ffffff" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="{slug}-clip"><rect width="{w}" height="{H}" rx="6"/></clipPath>
  </defs>
  <g clip-path="url(#{slug}-clip)">
    <rect width="{TILE}" height="{H}" fill="{tile}"/>
    <rect x="{TILE}" width="{lw}" height="{H}" fill="url(#{slug}-g)"/>
    <rect x="{TILE}" width="{lw}" height="14" fill="url(#{slug}-shine)"/>
    <rect x="{TILE}" width="1" height="{H}" fill="{c2}" fill-opacity=".5"/>
  </g>
  <rect x=".5" y=".5" width="{w - 1}" height="{H - 1}" rx="5.5" fill="none" stroke="{c2}" stroke-opacity=".55"/>
  <!-- icon: lobehub/lobe-icons ({icon}), MIT -->
  <svg x="8" y="5" width="18" height="18" viewBox="0 0 24 24"{keep}>{body}</svg>
  <text x="{TILE + lw / 2:g}" y="18.5" text-anchor="middle" fill="{text}" font-family="Verdana,DejaVu Sans,sans-serif" font-size="11" font-weight="700" text-rendering="geometricPrecision">{label}</text>
</svg>
"""


def fetch(path: str) -> str:
    req = urllib.request.Request(LIVE + path, headers={"user-agent": "travnie-badges-build"})
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            return res.read().decode()
    except (urllib.error.URLError, TimeoutError) as e:
        raise SystemExit(f"{path}: {e}; rerun later or use --offline") from e


def checked_svg(name: str, svg: str, icon: bool, *, embedded_webp: bool = False) -> str:
    """Reject non-SVG, unsafe or icon-less responses before anything is written."""
    checked = EMBEDDED_WEBP.sub("", svg, count=1) if embedded_webp else svg
    if not re.match(r"(?:<\?xml\s+[^?]*\?>)?\s*<svg\b", svg) or UNSAFE_SVG.search(checked):
        raise SystemExit(f"{name}: not a clean SVG")
    if icon and svg.count("<svg") < 2:  # badge = root svg + nested icon svg
        raise SystemExit(f"{name}: snapshot without icon, retry later")
    if not DRAWING.search(svg):
        raise SystemExit(f"{name}: empty SVG")
    return svg


def catalogue_href(value: str) -> str:
    """Keep remote catalogue links HTTPS and safe in Markdown and HTML cells."""
    try:
        parsed = urllib.parse.urlsplit(value) if isinstance(value, str) else None
        valid = (
            parsed is not None and parsed.scheme == "https" and parsed.hostname
            and parsed.username is None and not re.search(r"[\x00-\x20\x7f\\]", value)
        )
    except ValueError:
        valid = False
    if not valid:
        raise SystemExit(f"unsafe href in catalogue: {value!r}")
    return urllib.parse.quote(value, safe=":/?#[]@!$&'*+,;=%")


def snapshot_eco() -> tuple[list, list]:
    """Download ecosystem badges + marks, write only when all succeeded; return (eco rows, live rows)."""
    catalogue = json.loads(fetch("/badge/index.json"))
    rows, live, files = [], [], {}
    for row in catalogue["badges"]:
        if row["group"] == "Live":
            live.append((row["slug"], LIVE_LINKS.get(row["slug"], LIVE + "/badges/")))
            continue
        if row["group"] not in ECO_GROUPS:
            continue
        slug = row["slug"]
        if not SAFE_SLUG.fullmatch(slug):
            raise SystemExit(f"unsafe slug in catalogue: {slug!r}")
        self_hosted = row["group"] == "Self-hosted"
        fallback = LIVE + "/badges/"
        href = catalogue_href(row.get("href", fallback)) if self_hosted else ECO_LINKS.get(slug, fallback)
        files[f"{slug}.svg"] = checked_svg(slug, fetch(row["path"]), icon=True, embedded_webp=self_hosted)
        rows.append([row["group"], slug, row["label"], href])
    for slug in MARKS:
        files[f"mark-{slug}.svg"] = checked_svg(f"mark-{slug}", fetch(f"/badge/mark/{slug}.svg?size=128"), icon=False)
    old = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {"eco": []}
    for _, slug, *_ in old["eco"]:
        if SAFE_SLUG.fullmatch(slug) and f"{slug}.svg" not in files:
            (HERE / f"{slug}.svg").unlink(missing_ok=True)  # dropped upstream
    for name, svg in files.items():
        (HERE / name).write_text(svg)
    MANIFEST.write_text(manifest(rows, live))
    return rows, live


def manifest(rows, live) -> str:
    """One row per line: readable diffs."""
    lines = lambda xs: ",\n".join(" " + json.dumps(list(x)) for x in xs)  # noqa: E731
    return f'{{"eco": [\n{lines(rows)}\n], "live": [\n{lines(live)}\n]}}\n'


def md_text(s: str) -> str:
    return re.sub(r"([\[\]|\\])", r"\\\1", s)


def attr(s: str) -> str:
    return s.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")


def readme(rows, live) -> str:
    out = [
        "# Badges",
        "",
        "Brand badges for READMEs, comments and sites. 28 px tall, same style as `docs7.svg`.",
        "Generated by `build.py` (icons: [lobe-icons](https://github.com/lobehub/lobe-icons), MIT) - edit `BADGES` there, rerun, commit. Hand-made assets (including licenses): add the SVG file and its `EXTRA` row; rerun to refresh the catalogue.",
        "Ecosystem groups (Brand, Apps, Workshop, Bots, Reviewers, Mistral models) and marks are snapshots of the live service:"
        " change them in trvny/trvny `pages/functions/_shared/eco.js` (marks: also `MARKS` in `build.py`), deploy, then rerun `build.py` (not `BADGES`).",
        "",
        "- Markdown: `raw.githubusercontent.com` (fine on GitHub).",
        "- HTML / Pages / external sites: jsDelivr (proper `image/svg+xml`, cached; purge `https://purge.jsdelivr.net/gh/travnie/.github@main/assets/badges/<name>.svg` after changes).",
        "- Row of badges: separate with a space; in HTML add `style=\"vertical-align:middle\"` if mixed with text.",
        "",
    ]
    group = None
    for g, slug, label, href in rows:
        if g != group:
            group = g
            out += [f"## {g}", ""]
            if g == "Self-hosted":
                out += [
                    "Icons by [selfh.st](https://selfh.st/icons/) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), composed into badges.",
                    f"Examples from the [hub catalogue]({LIVE}/badges/). Use `/badge/selfhst/<slug>.svg` for other upstream icons.",
                    "Maintained in trvny/trvny `pages/functions/_shared/selfhst-icons.js`; deploy the hub, then rerun `build.py`.",
                    "",
                ]
            out += ["| Badge | Markdown | HTML |", "|---|---|---|"]
        md = f"[![{md_text(label)}]({RAW}/{slug}.svg)]({href})"
        html = f'<a href="{attr(href)}"><img src="{CDN}/{slug}.svg" alt="{attr(label)}" height="28"></a>'
        cell = lambda s: re.sub(r"(?<!\\)\|", r"\\|", s)  # noqa: E731 - unescaped pipes inside table code spans
        out.append(f"| {md} | `{cell(md)}` | `{cell(html)}` |")
        i = rows.index((g, slug, label, href))
        if i + 1 == len(rows) or rows[i + 1][0] != g:
            out.append("")
    marks = " ".join(f'<img src="{CDN}/mark-{m}.svg" alt="{m}" height="48">' for m in MARKS)
    out += [
        "## Marks",
        "",
        "Bare logos (128 px, scale freely): " + ", ".join(f"`mark-{m}.svg`" for m in MARKS) + ".",
        "",
        marks,
        "",
        "## Live (not snapshotted)",
        "",
        f"Rendered on request by [{LIVE}/badges/]({LIVE}/badges/) - counters refresh hourly, status every 2 min.",
        "Any badge there also takes `?label=`, `?color=` and (except counters/status, which show the probe result) `?value=`;"
        " any Primer Octicon via `/badge/o/<name>.svg`.",
        "",
        "| Badge | Markdown |",
        "|---|---|",
    ]
    for path, href in [*live, ("o/git-pull-request-agent.svg?label=agent%20PR&color=purple", None)]:
        src = f"{LIVE}/badge/{path}" + ("" if ".svg" in path else ".svg")
        md = f"[![{path}]({src})]({href})" if href else f"![{path}]({src})"
        out.append(f"| {md} | `{md}` |")
    out.append("")
    return "\n".join(out)


def main():
    icons = ICONS
    if not icons.is_dir():
        sys.exit(f"{icons} missing: npm pack @lobehub/icons-static-svg@1.101.0 && tar xzf lobehub-icons-static-svg-1.101.0.tgz")
    for _, slug, _, _ in EXTRA:
        asset = HERE / f"{slug}.svg"
        if not asset.is_file():
            sys.exit(f"Missing hand-made badge: {asset.name}")
        try:
            svg = asset.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            sys.exit(f"{slug}: SVG must be UTF-8")
        checked_svg(slug, svg, icon=False)
    font, scale = load_font()
    brands = {slug: checked_svg(slug, badge(slug, label, icon, c1, c2, ex, icons, font, scale), icon=True)
              for _, slug, label, icon, _, c1, c2, ex in BADGES}
    for slug, svg in brands.items():
        (HERE / f"{slug}.svg").write_text(svg)
    if "--offline" in sys.argv:
        if not MANIFEST.exists():
            sys.exit("--offline needs eco.json from an earlier online run")
        snap = json.loads(MANIFEST.read_text())
        eco, live = snap["eco"], snap["live"]
    else:
        eco, live = snapshot_eco()
    rows = [(g, s, l, h) for g, s, l, _, h, *_ in BADGES] + EXTRA + [tuple(r) for r in eco]
    order = {g: i for i, g in enumerate(ECO_GROUPS + ["Infra", "Routers", "Models", "Licenses"])}
    rows.sort(key=lambda r: order[r[0]])
    (HERE / "README.md").write_text(readme(rows, [tuple(r) for r in live]))
    print(f"{len(BADGES)} brand + {len(eco)} eco badges, {len(MARKS)} marks -> {HERE}")


if __name__ == "__main__":
    main()
