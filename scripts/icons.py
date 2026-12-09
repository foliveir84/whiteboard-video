"""Curated Iconify SVG search/fetch/sanitize + opt-in Gemini Image whiteboard illustration generator.

Waterfall contract:
  1. Always try Iconify API first (100% free, no API key, cached locally).
  2. Fall back to programmatic SVG if no Iconify icon fits.
  3. Only call `icons generate --confirmed` after explicit user approval in Gate 1 / Gate 2;
     if GEMINI_API_KEY is missing or out of quota/balance, return a graceful fallback payload.

Usage:
  icons.py search "<query>" [--tier cartoon|line|logo|all] [--limit 12] [--sheet out.html]
  icons.py fetch  "<prefix:name>" <out.svg> [--inline] [--prefix-id custom]
  icons.py generate "<prompt>" <out.png> --confirmed [--accent "#059669"]
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from common import die, settings_key
from media import record_media_source

ICONIFY_BASE = "https://api.iconify.design"
USER_AGENT = "WhiteboardVideoSkill/2.0 (+https://github.com/foliveir84/whiteboard-video)"
CACHE_DIR = Path.home() / ".cache" / "whiteboard-video" / "icons"

# Ordered by visual affinity to Whiteboard Crypto (thick black outline + selective cel color).
TIER_PREFIXES: dict[str, tuple[str, ...]] = {
    "cartoon": ("openmoji", "streamline-emojis", "noto", "fluent-emoji-flat"),
    "line": ("tabler", "lucide", "streamline", "phosphor"),
    "logo": ("logos", "simple-icons", "skill-icons"),
}

GEMINI_IMAGE_MODEL = "gemini-2.5-flash-image"


def _http_get_text(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json,image/svg+xml,*/*"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def rank_icon_ids(icon_ids: list[str], tier: str = "cartoon") -> list[str]:
    """Sort Iconify IDs ('prefix:name') so higher-priority packs in the chosen tier come first."""
    if tier == "all":
        order = TIER_PREFIXES["cartoon"] + TIER_PREFIXES["line"] + TIER_PREFIXES["logo"]
    else:
        order = TIER_PREFIXES.get(tier, TIER_PREFIXES["cartoon"])
    rank_map = {prefix: idx for idx, prefix in enumerate(order)}

    def _key(icon_id: str) -> tuple[int, int, str]:
        prefix, _, name = icon_id.partition(":")
        return (rank_map.get(prefix, len(order)), len(name), icon_id)

    seen: set[str] = set()
    unique: list[str] = []
    for iid in icon_ids:
        if iid not in seen and ":" in iid:
            seen.add(iid)
            unique.append(iid)
    return sorted(unique, key=_key)


def search_iconify(query: str, tier: str = "cartoon", limit: int = 12) -> list[str]:
    """Query Iconify /search restricted to curated collections for the requested tier."""
    q = query.strip()
    if not q:
        die("icons search query cannot be empty")
    if tier == "all":
        prefixes = TIER_PREFIXES["cartoon"] + TIER_PREFIXES["line"] + TIER_PREFIXES["logo"]
    elif tier in TIER_PREFIXES:
        prefixes = TIER_PREFIXES[tier]
    else:
        die(f"unknown tier '{tier}'. Choose from: cartoon, line, logo, all")

    params = urllib.parse.urlencode({
        "query": q,
        "prefixes": ",".join(prefixes),
        "limit": str(max(limit, 24)),
    })
    url = f"{ICONIFY_BASE}/search?{params}"
    try:
        payload = json.loads(_http_get_text(url))
    except Exception as err:
        die(f"Iconify search failed for '{q}': {err}")
    raw_icons = payload.get("icons") or []
    return rank_icon_ids(raw_icons, tier=tier)[:limit]


def _cache_path(icon_id: str) -> Path:
    prefix, sep, name = icon_id.partition(":")
    if not sep or not prefix or not name:
        die(f"invalid Iconify icon id '{icon_id}' (expected 'prefix:name', e.g. 'openmoji:bank')")
    safe_prefix = re.sub(r"[^a-zA-Z0-9_-]", "_", prefix)
    safe_name = re.sub(r"[^a-zA-Z0-9_-]", "_", name)
    return CACHE_DIR / safe_prefix / f"{safe_name}.svg"


def fetch_iconify_svg(icon_id: str) -> str:
    """Download raw SVG from Iconify with persistent local disk caching."""
    cpath = _cache_path(icon_id)
    if cpath.is_file():
        return cpath.read_text(encoding="utf-8")

    prefix, _, name = icon_id.partition(":")
    url = f"{ICONIFY_BASE}/{urllib.parse.quote(prefix, safe='')}/{urllib.parse.quote(name, safe='')}.svg"
    try:
        svg_text = _http_get_text(url)
    except Exception as err:
        die(f"Iconify fetch failed for '{icon_id}' ({url}): {err}")
    if "<svg" not in svg_text.lower():
        die(f"Iconify did not return valid SVG for '{icon_id}'")
    cpath.parent.mkdir(parents=True, exist_ok=True)
    cpath.write_text(svg_text, encoding="utf-8")
    return svg_text


def sanitize_svg_for_inline(svg_text: str, icon_id: str, id_prefix: str | None = None) -> str:
    """Make an Iconify SVG safe to inline alongside other SVGs in graphics/whiteboard.html.

    - Prefixes internal id="...", url(#...), and href="#..." references so multiple inline icons never collide.
    - Removes hardcoded width/height on the root <svg> tag while preserving viewBox.
    - Adds data-wb-icon="<icon_id>" and class="wb-icon" on the root <svg>.
    """
    slug = id_prefix or ("wbi_" + hashlib.sha1(icon_id.encode("utf-8")).hexdigest()[:8])
    cleaned = re.sub(r"<\?xml[^>]*\?>", "", svg_text, flags=re.I).strip()

    # Collect all defined IDs inside the SVG (single- or double-quoted)
    ids = {m[1] for m in re.findall(r"""\bid=(["'])([^"']+)\1""", cleaned)}
    for old_id in sorted(ids, key=len, reverse=True):
        new_id = f"{slug}_{old_id}"
        for q in ('"', "'"):
            cleaned = cleaned.replace(f"id={q}{old_id}{q}", f"id={q}{new_id}{q}")
            cleaned = cleaned.replace(f"url({q}#{old_id}{q})", f"url({q}#{new_id}{q})")
            cleaned = cleaned.replace(f"href={q}#{old_id}{q}", f"href={q}#{new_id}{q}")
            cleaned = cleaned.replace(f"xlink:href={q}#{old_id}{q}", f"xlink:href={q}#{new_id}{q}")
        cleaned = cleaned.replace(f"url(#{old_id})", f"url(#{new_id})")

    def _clean_root(match: re.Match[str]) -> str:
        attrs = match.group(1)
        attrs = re.sub(r"""\s(?:width|height)=(["'])[^"']*\1""", "", attrs)
        if 'data-wb-icon=' not in attrs:
            attrs += f' data-wb-icon="{html.escape(icon_id)}"'
        if re.search(r"""\bclass=(["'])""", attrs):
            attrs = re.sub(r"""\bclass=(["'])([^"']*)\1""", r'class=\1\2 wb-icon\1', attrs, count=1)
        else:
            attrs += ' class="wb-icon"'
        return f"<svg{attrs}>"

    cleaned = re.sub(r"<svg([^>]*)>", _clean_root, cleaned, count=1, flags=re.I)
    return cleaned


def build_contact_sheet_html(query: str, icon_ids: list[str], svg_map: dict[str, str]) -> str:
    """Build a self-contained HTML contact sheet of candidate icons on #FAF8F4 whiteboard paper."""
    cards = []
    for idx, iid in enumerate(icon_ids, 1):
        svg = sanitize_svg_for_inline(svg_map[iid], iid, id_prefix=f"sheet_{idx}")
        cards.append(
            f'<div class="card"><div class="preview">{svg}</div>'
            f'<div class="idx">#{idx}</div><div class="label">{html.escape(iid)}</div></div>'
        )
    return (
        "<!DOCTYPE html><html><head><meta charset='UTF-8'>"
        f"<title>Iconify Sheet: {html.escape(query)}</title><style>"
        "body{margin:0;padding:28px;background:#FAF8F4;color:#18181B;font:600 15px/1.3 system-ui,sans-serif;}"
        "h1{margin:0 0 18px;font-size:20px;} .grid{display:grid;grid-template-columns:repeat(3,220px);gap:18px;}"
        ".card{background:#fff;border:2px solid #18181B;border-radius:14px;padding:14px;text-align:center;"
        "box-shadow:3px 4px 0 rgba(24,24,27,0.12);} .preview{height:120px;display:flex;align-items:center;"
        "justify-content:center;} .preview svg{width:104px;height:104px;} .idx{font-size:12px;color:#059669;margin-top:6px;}"
        ".label{font-size:13px;word-break:break-all;margin-top:2px;}</style></head><body>"
        f"<h1>Iconify candidates for &ldquo;{html.escape(query)}&rdquo;</h1>"
        f"<div class='grid'>{''.join(cards)}</div></body></html>"
    )


def generate_gemini_illustration(prompt: str, out_path: str, accent: str = "#059669", confirmed: bool = False) -> dict:
    """Opt-in Tier-3 Whiteboard Crypto illustration generator using GEMINI_API_KEY.

    Requires confirmed=True. Never crashes on missing key or quota/billing errors; returns a
    structured dict with status='ok' or status='fallback' so the caller can keep Tier 1/2 assets.
    """
    if not confirmed:
        return {
            "status": "blocked",
            "reason": "Gemini generation requires explicit user confirmation (--confirmed).",
        }
    api_key = settings_key()
    if not api_key:
        return {
            "status": "fallback",
            "reason": "GEMINI_API_KEY not found; keep free Iconify or programmatic SVG.",
        }

    styled_prompt = (
        "Whiteboard Crypto explainer illustration on a pure solid #FFFFFF white background. "
        "Thick black hand-drawn ink marker outlines (3-5px), crisp 2-tone cel shading, minimal "
        f"selective accent color ({accent}) plus neutral charcoal/gray tones, zero background "
        "texture, zero drop shadow, zero text labels unless requested. Subject: "
        f"{prompt.strip()}"
    )
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_IMAGE_MODEL}:generateContent"
    )
    body = json.dumps({
        "contents": [{"parts": [{"text": styled_prompt}]}],
        "generationConfig": {"responseModalities": ["IMAGE"]},
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
            "User-Agent": USER_AGENT,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        detail = ""
        try:
            detail = err.read(512).decode("utf-8", errors="ignore")
        except Exception:
            pass
        return {
            "status": "fallback",
            "reason": f"Gemini Image API HTTP {err.code} (quota/billing/availability). Keep free Iconify/SVG.",
            "detail": detail[:240],
        }
    except Exception as err:
        return {
            "status": "fallback",
            "reason": f"Gemini Image request failed: {err}. Keep free Iconify/SVG.",
        }

    for cand in payload.get("candidates") or []:
        for part in (cand.get("content") or {}).get("parts") or []:
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                raw = base64.b64decode(inline["data"])
                out = os.path.abspath(out_path)
                os.makedirs(os.path.dirname(out), exist_ok=True)
                with open(out, "wb") as fh:
                    fh.write(raw)
                record_media_source(out, {
                    "kind": "gemini-illustration",
                    "model": GEMINI_IMAGE_MODEL,
                    "prompt": prompt.strip(),
                })
                return {"status": "ok", "out": out, "model": GEMINI_IMAGE_MODEL}

    return {
        "status": "fallback",
        "reason": "Gemini Image returned no image data; keep free Iconify/SVG.",
    }


def cmd_search(args: argparse.Namespace) -> None:
    results = search_iconify(args.query, tier=args.tier, limit=args.limit)
    print(json.dumps({"query": args.query, "tier": args.tier, "icons": results}, indent=2))
    if args.sheet and results:
        top = results[:6]
        svg_map = {iid: fetch_iconify_svg(iid) for iid in top}
        sheet_html = build_contact_sheet_html(args.query, top, svg_map)
        out_sheet = Path(args.sheet).resolve()
        out_sheet.parent.mkdir(parents=True, exist_ok=True)
        out_sheet.write_text(sheet_html, encoding="utf-8")
        print(f"Saved icon contact sheet: {out_sheet}", file=sys.stderr)


def cmd_fetch(args: argparse.Namespace) -> None:
    raw = fetch_iconify_svg(args.icon_id)
    svg = sanitize_svg_for_inline(raw, args.icon_id, id_prefix=args.prefix_id)
    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(svg + "\n")
    prefix = args.icon_id.partition(":")[0]
    record_media_source(out, {
        "kind": "icon",
        "icon_id": args.icon_id,
        "url": f"{ICONIFY_BASE}/{prefix}/{args.icon_id.partition(':')[2]}.svg",
        "credit": f"Iconify ({prefix})",
    })
    if args.inline:
        print(svg)
    else:
        print(f"Saved sanitized SVG: {out} ({args.icon_id})")


def cmd_generate(args: argparse.Namespace) -> None:
    result = generate_gemini_illustration(
        args.prompt, args.out, accent=args.accent, confirmed=args.confirmed
    )
    print(json.dumps(result, indent=2))
    if result["status"] == "blocked":
        sys.exit(2)


def main() -> None:
    ap = argparse.ArgumentParser(description="Curated Iconify SVG tools & opt-in Gemini whiteboard illustration generator.")
    sub = ap.add_subparsers(dest="subcmd", required=True)

    p_search = sub.add_parser("search", help="Search curated Iconify icon packs")
    p_search.add_argument("query", help="English keyword(s), e.g. 'bank', 'medicine', 'money'")
    p_search.add_argument("--tier", default="cartoon", choices=("cartoon", "line", "logo", "all"))
    p_search.add_argument("--limit", type=int, default=12)
    p_search.add_argument("--sheet", default="", help="Optional output .html path for visual contact sheet of top 6 results")
    p_search.set_defaults(func=cmd_search)

    p_fetch = sub.add_parser("fetch", help="Download and sanitize an Iconify SVG for inline whiteboard use")
    p_fetch.add_argument("icon_id", help="Iconify ID, e.g. openmoji:bank or tabler:arrow-right")
    p_fetch.add_argument("out", help="Output .svg path (e.g. project/media/icons/bank.svg)")
    p_fetch.add_argument("--inline", action="store_true", help="Print sanitized inline <svg> to stdout")
    p_fetch.add_argument("--prefix-id", default=None, help="Optional deterministic prefix for internal SVG IDs")
    p_fetch.set_defaults(func=cmd_fetch)

    p_gen = sub.add_parser("generate", help="Opt-in Tier-3 Gemini Image whiteboard illustration (requires --confirmed)")
    p_gen.add_argument("prompt", help="Concrete illustration subject")
    p_gen.add_argument("out", help="Output .png path (e.g. project/media/hero-pharmacist.png)")
    p_gen.add_argument("--accent", default="#059669", help="Primary brand accent hex color")
    p_gen.add_argument("--confirmed", action="store_true", help="Required flag proving explicit user approval")
    p_gen.set_defaults(func=cmd_generate)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
