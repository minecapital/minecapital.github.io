#!/usr/bin/env python3
"""Build the MORGEN BRIEF static site.

Reads:   site.yaml, data/deals.yaml, content/<lang>/**/*.md, templates/, static/
Writes:  _site/  (published to GitHub Pages by .github/workflows/deploy.yml)

Run locally:  python3 build.py   then open _site/index.html (or: python3 -m http.server -d _site)
"""
from __future__ import annotations

import datetime as dt
import math
import re
import shutil
from pathlib import Path

import markdown
import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).parent
OUT = ROOT / "_site"
SECTIONS = ("markets", "ma")
# Default M&A sub-sections (overridable with `ma_sectors:` in site.yaml)
DEFAULT_MA_SECTORS = [
    {"key": "industrial", "code": "IND"},
    {"key": "healthcare", "code": "HC"},
    {"key": "energy", "code": "NRG"},
]

MONTHS = {
    "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    "it": ["gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"],
    "es": ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"],
}


def fmt_date(d, lang):
    if not d:
        return ""
    if isinstance(d, str):
        d = dt.date.fromisoformat(d)
    return f"{d.day:02d} {MONTHS[lang][d.month - 1]} {d.year}"


MONTHS_LONG = {
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
    "it": ["Gennaio", "Febbraio", "Marzo", "Aprile", "Maggio", "Giugno", "Luglio", "Agosto", "Settembre", "Ottobre", "Novembre", "Dicembre"],
    "es": ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"],
}


def fmt_short(d, lang):
    return f"{d.day} {MONTHS[lang][d.month - 1]}"


def localized(value, lang):
    if isinstance(value, dict):
        return value.get(lang) or next(iter(value.values()))
    return value or ""


def read_markdown(path: Path):
    text = path.read_text(encoding="utf-8")
    meta, body = {}, text
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", text, re.S)
    if m:
        meta = yaml.safe_load(m.group(1)) or {}
        body = m.group(2)
    html = markdown.markdown(body, extensions=["tables", "attr_list", "sane_lists", "smarty"])
    words = len(re.findall(r"\w+", body))
    meta.setdefault("tags", [])
    meta["html"] = html
    meta["minutes"] = max(1, math.ceil(words / 220))
    meta["slug"] = path.stem
    d = meta.get("date")
    if isinstance(d, str):
        d = dt.date.fromisoformat(d)
    meta["date"] = d
    return meta


def main():
    site = yaml.safe_load((ROOT / "site.yaml").read_text(encoding="utf-8"))
    deals_raw = yaml.safe_load((ROOT / "data" / "deals.yaml").read_text(encoding="utf-8")) or []
    langs = list(site["languages"].keys())
    base = site["base_url"].rstrip("/")
    ma_sectors = site.get("ma_sectors") or DEFAULT_MA_SECTORS
    # Cache-busting: a short hash of CSS+JS, appended as ?v=... so browsers reload them after each update
    import hashlib
    asset_v = hashlib.sha1(b"".join(p.read_bytes() for p in sorted((ROOT / "static").rglob("*")) if p.is_file())).hexdigest()[:8]
    sector_keys = [s["key"] for s in ma_sectors]

    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["html"]))
    env.filters["date"] = fmt_date

    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "static", OUT / "static")
    (OUT / ".nojekyll").write_text("")

    # Load all content first so pages can link to their translations
    content = {}
    for lang in langs:
        cdir = ROOT / "content" / lang
        about = cdir / "about.md"
        content[lang] = {
            "about": read_markdown(about) if about.exists() else None,
            **{
                s: sorted(
                    (read_markdown(p) for p in (cdir / s).glob("*.md")) if (cdir / s).exists() else [],
                    key=lambda a: a["date"] or dt.date.min,
                    reverse=True,
                )
                for s in SECTIONS
            },
        }

    sitemap = []

    def write(rel: str, html: str):
        target = OUT / rel.strip("/") / "index.html" if not rel.endswith(".html") else OUT / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding="utf-8")

    def alternates(path_for_lang):
        """path_for_lang(lang) -> url path or None if that translation doesn't exist."""
        out = {}
        for lg in langs:
            p = path_for_lang(lg)
            out[lg] = p if p else f"/{lg}/"
        return out

    for lang in langs:
        L = site["languages"][lang]
        c = content[lang]
        deals = []
        for d in sorted(deals_raw, key=lambda x: str(x["date"]), reverse=True):
            deals.append({
                **d,
                "date_fmt": fmt_date(d["date"], lang),
                "sector": localized(d.get("sector"), lang),
                "target": localized(d.get("target"), lang),
                "value": localized(d.get("value"), lang),
                "region": localized(d.get("region"), lang),
                "status_label": L["t"].get(f"st_{d.get('status', 'announced')}", d.get("status")),
                "article_url": f"/{lang}/ma/{d['article']}/" if d.get("article") else None,
                "group": d.get("group", ""),
            })

        # M&A sub-sections (Industrial / Healthcare / Energy ...)
        sectors = []
        for sec in ma_sectors:
            key = sec["key"]
            arts = [a for a in c["ma"] if a.get("sector") == key]
            sectors.append({
                "key": key,
                "code": sec.get("code", key[:3].upper()),
                "label": L["t"].get(f"sec_{key}", key.title()),
                "url": f"/{lang}/ma/{key}/",
                "articles": arts,
                "deals": [d for d in deals if d["group"] == key],
            })
        other_ma = [a for a in c["ma"] if a.get("sector") not in sector_keys]
        sector_by_key = {x["key"]: x for x in sectors}

        # Week-by-week M&A news (front matter `week: 2026-W50`)
        by_week = {}
        for a in c["ma"]:
            if a.get("week"):
                by_week.setdefault(str(a["week"]), []).append(a)
        weeks = []
        for wk in sorted(by_week, reverse=True):
            y, w = wk.split("-W")
            mon = dt.date.fromisocalendar(int(y), int(w), 1)
            sun = mon + dt.timedelta(days=6)
            weeks.append({"key": wk, "num": int(w), "start": fmt_short(mon, lang), "end": fmt_short(sun, lang),
                          "year": sun.year, "articles": sorted(by_week[wk], key=lambda a: a["date"], reverse=True)})
        # Deal of the month (front matter `dotm: true`), newest first
        dotms = sorted([a for a in c["ma"] if a.get("dotm")], key=lambda a: a["date"], reverse=True)
        for a in dotms:
            a["month_label"] = f"{MONTHS_LONG[lang][a['date'].month - 1]} {a['date'].year}"
        for a in c["ma"]:
            a["sector_code"] = {x["key"]: x["code"] for x in sectors}.get(a.get("sector"), "M&A")
            a["sector_label"] = sector_by_key[a["sector"]]["label"] if a.get("sector") in sector_by_key else ""

        common = dict(asset_v=asset_v, site=site, L=L, t=L["t"], lang=lang, langs=langs, base=base,
                      year=dt.date.today().year, today=fmt_date(dt.date.today(), lang),
                      ma_sectors=sectors, active_sub=None, ticker=deals[:15])

        def render(tpl, rel, active, title, desc, alts, **kw):
            ctx = {**common, **kw}
            html = env.get_template(tpl).render(
                **ctx, active=active, page_title=title, page_desc=desc,
                path=rel, alternates=alts)
            write(rel, html)
            sitemap.append((rel, alts))

        # Home
        latest = sorted(
            [dict(a, section="markets") for a in c["markets"]] + [dict(a, section="ma") for a in c["ma"]],
            key=lambda a: a["date"] or dt.date.min, reverse=True)
        render("home.html", f"/{lang}/", "home", f"{site['name']} — {L['tagline']}", L["description"],
               alternates(lambda lg: f"/{lg}/"),
               lead=latest[0] if latest else None, latest=latest[1:7],
               markets=c["markets"][:5], deals=deals[:5])

        # About
        if c["about"]:
            render("page.html", f"/{lang}/about/", "about", f"{c['about']['title']} — {site['name']}",
                   c["about"].get("summary", L["description"]), alternates(lambda lg: f"/{lg}/about/"),
                   page=c["about"])

        # Financial markets list
        render("list.html", f"/{lang}/markets/", "markets", f"{L['nav']['markets']} — {site['name']}",
               L["description"], alternates(lambda lg: f"/{lg}/markets/"),
               section="markets", heading=L["nav"]["markets"], kicker=L["t"]["markets_wrap"],
               articles=c["markets"])

        # M&A: deal tracker + analysis list
        render("ma.html", f"/{lang}/ma/", "ma", f"{L['t']['deal_tracker']} — {site['name']}",
               L["description"], alternates(lambda lg: f"/{lg}/ma/"),
               deals=deals, articles=other_ma, sectors=sectors, weeks=weeks, dotms=dotms)

        # M&A sector pages: /<lang>/ma/<sector>/
        for sec in sectors:
            render("ma_sector.html", sec["url"], "ma", f"{L['nav']['ma']} · {sec['label']} — {site['name']}",
                   L["description"], alternates(lambda lg, k=sec["key"]: f"/{lg}/ma/{k}/"),
                   sec=sec, active_sub=sec["key"])

        # Articles
        for s in SECTIONS:
            for a in c[s]:
                slug = a["slug"]
                alts = alternates(lambda lg, s=s, slug=slug:
                                  f"/{lg}/{s}/{slug}/" if any(x["slug"] == slug for x in content[lg][s]) else None)
                sec = sector_by_key.get(a.get("sector")) if s == "ma" else None
                render("article.html", f"/{lang}/{s}/{slug}/", s, f"{a['title']} — {site['name']}",
                       a.get("summary", ""), alts, a=a, section=s, sec=sec,
                       active_sub=sec["key"] if sec else None)

    # Root: send visitors to their browser language
    (OUT / "index.html").write_text(env.get_template("root.html").render(site=site, langs=langs, base=base),
                                    encoding="utf-8")
    (OUT / "404.html").write_text(env.get_template("404.html").render(site=site, langs=langs, base=base),
                                  encoding="utf-8")

    # SEO: sitemap with language alternates + robots.txt
    today = dt.date.today().isoformat()
    urls = []
    for rel, alts in sitemap:
        links = "".join(f'<xhtml:link rel="alternate" hreflang="{lg}" href="{base}{p}"/>' for lg, p in alts.items())
        urls.append(f"<url><loc>{base}{rel}</loc><lastmod>{today}</lastmod>{links}</url>")
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">'
        + "".join(urls) + "</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n")
    print(f"Built {len(sitemap)} pages into {OUT}")


if __name__ == "__main__":
    main()
