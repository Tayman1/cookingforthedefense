#!/usr/bin/env python3
"""Build the Cooking for the Defense site.

Reads content/site.json and every content/episodes/*.json, writes plain HTML
into the repo root (index.html, episodes/<slug>/index.html, 404.html).
Adding an episode = drop <slug>.json (+ <slug>.jpg) in content/episodes/ and
run:  python3 tools/build.py
"""
import json, shutil, html, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
e = html.escape


def load():
    site = json.loads((CONTENT / "site.json").read_text())
    eps = [json.loads(p.read_text()) for p in sorted((CONTENT / "episodes").glob("*.json"))]
    eps.sort(key=lambda x: x["number"], reverse=True)
    return site, eps


def fmt_item(text):
    # Mark estimated amounts (the "*") with a small, explained marker.
    return e(text).replace("*", '<span class="est" title="Estimate from the video">*</span>')


def page(site, title, desc, body, depth, og_image=None, og_path="", extra_head="", up=None, csp=""):
    base = site.get("base_url", "").rstrip("/")
    if up is None:
        up = "../" * depth
    og = ""
    if base:
        og += f'<link rel="canonical" href="{e(base + "/" + og_path)}">\n'
        og += f'<meta property="og:url" content="{e(base + "/" + og_path)}">\n'
        if og_image:
            og += f'<meta property="og:image" content="{e(base + "/" + og_image)}">\n'
            og += '<meta name="twitter:card" content="summary_large_image">\n'
    links = " ".join(f'<a href="{e(l["url"])}" rel="noopener">{e(l["label"])}</a>' for l in site["links"])
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self'; {csp}style-src 'self'; base-uri 'none'; form-action 'none'; upgrade-insecure-requests">
<meta name="referrer" content="strict-origin-when-cross-origin">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{e(site['title'])}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
{og}<meta name="theme-color" content="#1d2433">
<link rel="icon" href="{up}assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{up}assets/style.css">
{extra_head}</head>
<body>
<header class="top"><a class="brand" href="{up}index.html">Cooking for the Defense</a></header>
<main>
{body}
</main>
<footer class="foot"><nav><a href="{up}what-i-use/index.html">What I use</a> {links}</nav><p>&copy; {e(site['title'])}</p></footer>
</body>
</html>
"""


def episode_page(site, ep):
    groups = []
    for g in ep["ingredient_groups"]:
        head = f'<h3>{e(g["name"])}</h3>' if g["name"] else ""
        items = "".join(f"<li>{fmt_item(i)}</li>" for i in g["items"])
        groups.append(f"{head}<ul>{items}</ul>")
    steps = "".join(f"<li>{e(s)}</li>" for s in ep["steps"])
    watch = "".join(f'<a class="btn" href="{e(w["url"])}" rel="noopener">{e(w["label"])}</a>' for w in ep.get("watch", []))
    note = f'<p class="note">{fmt_item(ep["note"])}</p>' if ep.get("note") else ""
    img = f"episodes/{ep['slug']}/{ep['image']}"
    body = f"""<article class="recipe">
<p class="kicker">Episode {ep['number']} &middot; {e(ep.get('case_name', ''))}</p>
<h1>{e(ep['title'])}</h1>
<img class="hero" src="{e(ep['image'])}" alt="{e(ep['image_alt'])}" width="1200" height="675">
<p class="lede">{e(site['tagline'])} {e(ep['intro'])}</p>
<p class="meta">Serves {e(ep['serves'])}</p>
{note}
<section><h2>Ingredients</h2>{''.join(groups)}</section>
<section><h2>Steps</h2><ol class="steps">{steps}</ol></section>
<section class="watch"><h2>Watch the episode</h2><p>See the whole cook, and the verdict.</p>{watch}</section>
<p class="back"><a href="../../index.html">&larr; All episodes</a></p>
</article>"""
    ld = {
        "@context": "https://schema.org", "@type": "Recipe",
        "name": ep["title"], "description": ep["summary"],
        "recipeYield": f"{ep['serves']} servings",
        "recipeIngredient": [i.replace("*", "") for g in ep["ingredient_groups"] for i in g["items"]],
        "recipeInstructions": [{"@type": "HowToStep", "text": s} for s in ep["steps"]],
        "keywords": ", ".join(ep.get("keywords", [])),
        "datePublished": ep.get("date", ""),
    }
    base = site.get("base_url", "").rstrip("/")
    if base:
        ld["image"] = [f"{base}/{img}"]
    extra = '<script type="application/ld+json">' + json.dumps(ld).replace("</", "<\\/") + "</script>\n"
    return page(site, f"{ep['title']} | {site['title']} Ep. {ep['number']}", ep["summary"], body, 2,
                og_image=img, og_path=f"episodes/{ep['slug']}/", extra_head=extra)


ICONS = {
    "pan": '<circle cx="26" cy="34" r="16"/><path d="M42 34h18"/><circle cx="26" cy="34" r="10"/>',
    "knife": '<path d="M8 40c14-2 30-12 40-24l4 4C44 32 26 42 8 40z"/><path d="M50 18l8-8"/>',
    "tool": '<path d="M20 8v20"/><path d="M14 8v12a6 6 0 0012 0V8"/><path d="M20 28v28"/><path d="M44 8c-6 6-6 16 0 20v28"/>',
    "bowl": '<path d="M8 28h48c0 14-10 22-24 22S8 42 8 28z"/><path d="M22 56h20"/>',
    "home": '<path d="M12 22h30v18a10 10 0 01-10 10h-10a10 10 0 01-10-10z"/><path d="M42 26h4a6 6 0 010 12h-4"/><path d="M20 8c-2 4 2 6 0 10M30 8c-2 4 2 6 0 10"/>',
    "sponge": '<rect x="10" y="20" width="44" height="26" rx="6"/><path d="M10 30h44"/>',
    "bottle": '<path d="M27 8h10v10l5 8v28a4 4 0 01-4 4H26a4 4 0 01-4-4V26l5-8z"/><path d="M22 34h20"/>',
    "oven": '<rect x="8" y="14" width="48" height="36" rx="4"/><rect x="14" y="20" width="26" height="24" rx="2"/><path d="M48 22v2M48 32v2M48 42v2"/>',
    "paw": '<circle cx="32" cy="40" r="10"/><circle cx="16" cy="26" r="5"/><circle cx="26" cy="16" r="5"/><circle cx="38" cy="16" r="5"/><circle cx="48" cy="26" r="5"/>',
}


SPEAKER = ('<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path class="cone" d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5z"/>'
           '<path class="wave" d="M15 9a4 4 0 010 6M17.5 6.5a7.7 7.7 0 010 11"/></svg>')


def gear_page(site, gear):
    any_link = any(i.get("link") for g in gear["groups"] for i in g["items"])
    nav = "".join(f'<a href="#{slugify(g["name"])}">{e(g["name"])}</a>' for g in gear["groups"])
    sections = []
    for g in gear["groups"]:
        cards = []
        for i in g["items"]:
            if i.get("image"):
                seen = f'<span class="shelf-badge">{e(i["seen_in"])}</span>' if i.get("seen_in") else ""
                pic = (f'<div class="shelf-pic"><img src="{e(i["image"])}" alt="{e(i.get("image_alt", i["name"]))}" '
                       f'width="600" height="450" loading="lazy">{seen}</div>')
            else:
                pic = (f'<div class="shelf-pic shelf-ph" aria-hidden="true"><svg viewBox="0 0 64 64" width="64" height="64">'
                       f'{ICONS.get(g.get("icon", ""), "")}</svg></div>')
            btn = (f'<a class="shelf-btn" href="{e(i["link"])}" rel="sponsored noopener">{e(i.get("link_label", "See it"))}</a>'
                   if i.get("link") else "")
            name = e(i["name"])
            if i.get("say"):
                # A button beside the brand that plays how to say it (assets/say.js).
                brand = e(i["brand"])
                # Keep the button on the same line as the brand's last word.
                head, last = re.fullmatch(r"(.*[ -])?([^ -]+)", i["brand"]).groups()
                name = (f'{e(head or "")}<span class="say-wrap">{e(last)}<button class="say" type="button" data-say="say/{e(i["say"])}" '
                        f'aria-label="Hear how to say {brand}" title="Hear how to say {brand}" hidden>{SPEAKER}</button></span>'
                        + e(i["name"][len(i["brand"]):]))
            cards.append(f'<li class="shelf-card">{pic}<div class="shelf-body"><h3>{name}</h3>'
                         f'<p>{e(i["note"])}</p>{btn}</div></li>')
        sections.append(f'<section class="shelf-group" id="{slugify(g["name"])}"><h2>{e(g["name"])}</h2>'
                        f'<ul class="shelf">{"".join(cards)}</ul></section>')
    amazon = any(re.search(r"(^|[./])(amazon\.com|amzn\.to)(/|$)", re.sub(r"^https?://", "", i.get("link", "")).split("?")[0])
                 for g in gear["groups"] for i in g["items"])
    disc_text = gear["disclosure"] + (" As an Amazon Associate I earn from qualifying purchases." if amazon else "")
    disc = f'<p class="disclosure">{e(disc_text)}</p>' if any_link else ""
    body = f"""<article class="gear-page">
<header class="shelf-head">
<p class="kicker">Exhibit A</p>
<h1>{e(gear['title'])}</h1>
<p class="lede">{e(gear['intro'])}</p>
{disc}
<nav class="shelf-nav" aria-label="Categories">{nav}</nav>
</header>
{''.join(sections)}
<p class="back"><a href="../index.html">&larr; All episodes</a></p>
</article>"""
    return page(site, f"{gear['title']} | {site['title']}", gear["intro"], body, 1, og_path="what-i-use/",
                extra_head='<script src="../assets/say.js" defer></script>\n' if any(i.get("say") for g in gear["groups"] for i in g["items"]) else "",
                csp="media-src 'self'; script-src 'self'; ")


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def home_page(site, eps):
    cards = "".join(f"""<li class="card"><a href="episodes/{e(ep['slug'])}/index.html">
<img src="episodes/{e(ep['slug'])}/{e(ep['image'])}" alt="{e(ep['image_alt'])}" width="1200" height="675" loading="lazy">
<span class="kicker">Episode {ep['number']}</span>
<span class="card-title">{e(ep['title'])}</span>
<span class="card-sum">{e(ep['summary'])}</span></a></li>""" for ep in eps)
    links = "".join(f'<a class="btn" href="{e(l["url"])}" rel="noopener">{e(l["label"])}</a>' for l in site["links"])
    body = f"""<section class="intro">
<h1>{e(site['title'])}</h1>
<p class="lede">{e(site['tagline'])}</p>
<div class="links">{links}</div>
</section>
<section><h2>Recipes</h2><ul class="cards">{cards}</ul></section>"""
    og = f"episodes/{eps[0]['slug']}/{eps[0]['image']}" if eps else None
    return page(site, site["title"], site["tagline"], body, 0, og_image=og, og_path="")


def main():
    site, eps = load()
    out_eps = ROOT / "episodes"
    if out_eps.exists():
        shutil.rmtree(out_eps)
    for ep in eps:
        if not re.fullmatch(r"[a-z0-9-]+", ep["slug"]):
            raise SystemExit(f"bad slug: {ep['slug']}")
        d = out_eps / ep["slug"]
        d.mkdir(parents=True)
        (d / "index.html").write_text(episode_page(site, ep))
        shutil.copy(CONTENT / "episodes" / ep["image"], d / ep["image"])
    (ROOT / "index.html").write_text(home_page(site, eps))
    gear_file = CONTENT / "gear.json"
    if gear_file.exists():
        d = ROOT / "what-i-use"
        d.mkdir(exist_ok=True)
        gear = json.loads(gear_file.read_text())
        for grp in gear["groups"]:
            for it in grp["items"]:
                if it.get("image"):
                    if not re.fullmatch(r"[a-z0-9-]+\.(jpg|png|webp)", it["image"]):
                        raise SystemExit(f"bad image name: {it['image']}")
                    shutil.copy(CONTENT / "gear" / it["image"], d / it["image"])
                if it.get("say"):
                    if not re.fullmatch(r"[a-z0-9-]+\.mp3", it["say"]) or not it["name"].startswith(it["brand"]):
                        raise SystemExit(f"bad say or brand: {it['name']}")
                    (d / "say").mkdir(exist_ok=True)
                    shutil.copy(CONTENT / "gear" / "say" / it["say"], d / "say" / it["say"])
        (d / "index.html").write_text(gear_page(site, gear))
    base = site.get("base_url", "").rstrip("/")
    home = (base + "/") if base else "/"
    # 404.html is served at any missing path, so it needs absolute links.
    (ROOT / "404.html").write_text(page(site, "Page not found", site["tagline"],
        f'<section class="intro"><h1>Not found</h1><p><a href="{e(home)}">Go to the recipes</a></p></section>', 0, up=home))
    if base:
        urls = [base + "/"] + [f"{base}/episodes/{ep['slug']}/" for ep in eps]
        if (CONTENT / "gear.json").exists():
            urls.append(f"{base}/what-i-use/")
        (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join(f"<url><loc>{e(u)}</loc></url>\n" for u in urls) + "</urlset>\n")
    print(f"built {len(eps)} episode(s)")


if __name__ == "__main__":
    main()
