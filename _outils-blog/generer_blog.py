#!/usr/bin/env python3
"""Générateur des articles de blog de centrehaiko.com (site statique Netlify).

Usage :
    python3 _outils-blog/generer_blog.py site _outils-blog/articles/*.py

Pour chaque source d'article (fichier .py qui définit ARTICLE = {...}) :
  - crée ou met à jour  site/post/<slug>.html  à partir d'un article existant
    du site (même en-tête, même pied de page, même mise en page) ;
  - ajoute l'article dans site/blog.html (« À la une » pour le plus récent,
    carte dans la grille pour les autres) ;
  - ajoute l'adresse dans site/sitemap.xml.

Le script est idempotent : on peut le relancer autant de fois qu'on veut.
Si le dossier « site » a été remplacé par un nouvel export Claude Design,
il remet en place tous les articles générés.

Format d'une source (voir les fichiers du dossier articles/) :
ARTICLE = {
  "slug": "mot-cle-sans-accents",
  "title": "Titre complet (seul H1, contient le mot-clé)",
  "title_em": "partie finale du titre affichée en italique bleu (facultatif)",
  "seo_title": "balise title, 40 à 65 caractères",
  "meta": "méta-description, 130 à 160 caractères",
  "keyword": "mot-clé principal",
  "date": "AAAA-MM-JJ",
  "category": "Visage" | "Corps" | "Prénatal",
  "image": "/images/xxx.webp", "image_alt": "texte alternatif avec le mot-clé",
  "body": [ ("p", "texte avec [lien](/page) et **gras**"), ("h2", "Titre"),
            ("h3", "Sous-titre"), ("ul", ["élément", ...]),
            ("img", "/images/yyy.webp", "texte alternatif") ],
  "faq": [ ("Question ?", "Réponse."), ... ],
}
"""
import html
import json
import re
import runpy
import sys
import unicodedata
from pathlib import Path

DOMAIN = "https://www.centrehaiko.com"
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
        "août", "septembre", "octobre", "novembre", "décembre"]
CATEGORIES = ("Visage", "Corps", "Prénatal")
# Article existant servant de gabarit (en-tête, pied de page, styles)
GABARITS = ["lifting-naturel-sans-injection-combien-de-seances.html",
            "microneedling-ou-hydraneedling-marseille.html"]

BLUE = "rgb(0, 10, 255)"
YELLOW = "rgb(255, 250, 34)"

S_P = 'margin: 0px; font-size: 17px; font-weight: 300; line-height: 1.75; white-space: pre-line;'
S_H2 = ('margin: 28px 0px 0px; scroll-margin-top: 20px; font-size: clamp(24px, 2.4vw, 32px); '
        'font-weight: 500; letter-spacing: -0.04em; line-height: 1.18; white-space: pre-line;')
S_H3 = 'margin: 12px 0px 0px; font-size: 19px; font-weight: 500; letter-spacing: -0.02em; line-height: 1.3;'
S_UL = 'margin: 0px; padding: 0px; list-style: none; display: flex; flex-direction: column; gap: 8px;'
S_LI = 'display: flex; gap: 12px; font-size: 16.5px; font-weight: 300; line-height: 1.65; white-space: pre-line;'
S_DOT = (f'flex: 0 0 auto; width: 7px; height: 7px; margin-top: 10px; border-radius: 999px; '
         f'background: {YELLOW}; border: 1.5px solid {BLUE};')
S_A_IN = f'color: {BLUE}; text-decoration: underline 2px {YELLOW}; text-underline-offset: 3px;'


def slugify(txt):
    t = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return t


def date_fr(iso):
    a, m, j = iso.split("-")
    jour = "1er" if int(j) == 1 else str(int(j))
    return f"{jour} {MOIS[int(m) - 1]} {a}"


def esc(t):
    return html.escape(t, quote=False)


def attr(t):
    return html.escape(t, quote=True)


def sc(t):
    return f'<span class="sc-interp">{esc(t)}</span>'


def inline(text):
    """[texte](url) -> lien ; **texte** -> gras ; le reste échappé."""
    out = []
    pos = 0
    for m in re.finditer(r"\[([^\]]+)\]\(([^)\s]+)\)|\*\*([^*]+)\*\*", text):
        if m.start() > pos:
            out.append(f"<span>{sc(text[pos:m.start()])}</span>")
        if m.group(1):
            label, url = m.group(1), m.group(2)
            if url.startswith("http") and "centrehaiko.com" not in url:
                out.append(f'<a href="{attr(url)}" target="_blank" rel="noopener" style="{S_A_IN}">{sc(label)}</a>')
            else:
                out.append(f'<a href="{attr(url)}" target="_self" style="{S_A_IN}">{sc(label)}</a>')
        else:
            out.append(f'<strong style="font-weight: 600;">{sc(m.group(3))}</strong>')
        pos = m.end()
    if pos < len(text):
        out.append(f"<span>{sc(text[pos:])}</span>")
    return "".join(out)


def plain(text):
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return text.replace("**", "")


def img_size(site, src):
    try:
        from PIL import Image
        with Image.open(site / src.lstrip("/")) as im:
            return im.size
    except Exception:
        return None


def charger(paths):
    arts = []
    for p in paths:
        a = runpy.run_path(str(p))["ARTICLE"]
        for k in ("slug", "title", "seo_title", "meta", "keyword", "date", "category", "image", "image_alt", "body", "faq"):
            if k not in a:
                sys.exit(f"{p} : champ manquant « {k} »")
        if a["category"] not in CATEGORIES:
            sys.exit(f"{p} : catégorie inconnue « {a['category']} » (Visage, Corps ou Prénatal)")
        a["_src"] = p
        arts.append(a)
    return arts


def corps_html(a, site):
    blocs, toc, ids = [], [], set()

    def uid(t):
        base = slugify(t) or "section"
        i, u = 2, base
        while u in ids:
            u = f"{base}-{i}"
            i += 1
        ids.add(u)
        return u

    for b in a["body"]:
        kind = b[0]
        if kind == "p":
            blocs.append(f'<p style="{S_P}">{inline(b[1])}</p>')
        elif kind == "h2":
            i = uid(b[1])
            toc.append((i, b[1]))
            blocs.append(f'<h2 id="{i}" style="{S_H2}">{sc(b[1])}</h2>')
        elif kind == "h3":
            blocs.append(f'<h3 id="{uid(b[1])}" style="{S_H3}">{sc(b[1])}</h3>')
        elif kind == "ul":
            lis = "".join(f'<li style="{S_LI}"><span style="{S_DOT}"></span><span>{inline(x)}</span></li>' for x in b[1])
            blocs.append(f'<ul style="{S_UL}">{lis}</ul>')
        elif kind == "img":
            src, alt = b[1], b[2]
            blocs.append(
                f'<figure style="margin: 16px 0px;"><img src="{attr(src)}" alt="{attr(alt)}" '
                f'width="780" height="446" style="display: block; width: 100%; '
                f'aspect-ratio: 1.75 / 1; object-fit: cover; border-radius: 32px;" loading="lazy" '
                f'decoding="async"></figure>')
        else:
            sys.exit(f"Bloc inconnu : {kind}")
    faq_titre = f"FAQ : {a['keyword']}"
    faq_id = uid(faq_titre)
    toc.append((faq_id, faq_titre))
    plus = (f'<span class="faqplus" aria-hidden="true" style="flex: 0 0 auto; width: 28px; height: 28px; '
            f'border-radius: 999px; background: rgb(201, 204, 255); color: {BLUE}; display: flex; '
            f'align-items: center; justify-content: center; font-size: 17px; transition: transform 0.2s;">+</span>')
    details = []
    for q, r in a["faq"]:
        details.append(
            '<details style="border-radius: 24px; background: rgb(255, 255, 255); padding: 4px 6px;">'
            '<summary style="cursor: pointer; display: flex; align-items: center; justify-content: space-between; gap: 14px; padding: 14px 16px;">'
            f'<h3 style="margin: 0px; font-size: 15.5px; font-weight: 500; line-height: 1.4;">{sc(q)}</h3>{plus}</summary>'
            '<div style="padding: 0px 16px 16px; display: flex; flex-direction: column; gap: 8px;">'
            f'<p style="margin: 0px; font-size: 15px; font-weight: 300; line-height: 1.7; white-space: pre-line;">{inline(r)}</p>'
            '</div></details>')
    faq = ('<section style="display: flex; flex-direction: column; gap: 10px; margin-top: 28px;">'
           f'<h2 id="{faq_id}" style="margin: 0px 0px 6px; scroll-margin-top: 20px; font-size: clamp(24px, 2.4vw, 32px); '
           f'font-weight: 500; letter-spacing: -0.04em;">{sc(faq_titre)}</h2>' + "".join(details) + '</section>')
    return "\n        ".join(blocs), toc, faq


def nb_mots(a):
    txt = [a["title"]]
    for b in a["body"]:
        if b[0] in ("p", "h2", "h3"):
            txt.append(plain(b[1]))
        elif b[0] == "ul":
            txt += [plain(x) for x in b[1]]
    for q, r in a["faq"]:
        txt += [q, plain(r)]
    return len(" ".join(txt).split())


def article_html(a, site, gabarit, recents):
    g = gabarit
    titre = a["title"]
    em = a.get("title_em") or ""
    if em and titre.endswith(em):
        h1 = sc(titre[: -len(em)].rstrip()) + f' <em style="font-weight: 300; color: {BLUE};">{sc(em)}</em>'
    else:
        h1 = sc(titre)
    url = f"{DOMAIN}/post/{a['slug']}"
    img_abs = DOMAIN + a["image"]
    contenu, toc, faq = corps_html(a, site)
    minutes = max(3, round(nb_mots(a) / 230))

    toc_html = "".join(
        f'<a href="#{i}" class="scp0" style="font-size: 13px; line-height: 1.45; color: rgb(0, 0, 0); '
        f'text-decoration: none; padding: 4px 0px 4px 12px; border-left: 2px solid rgba(0, 10, 255, 0.15);">{sc(t)}</a>'
        for i, t in toc)

    article = f'''<main><article>
  <header style="padding: clamp(20px, 3vw, 40px) clamp(20px, 4vw, 48px) clamp(24px, 3vw, 40px); display: flex; flex-direction: column; align-items: center; gap: 20px; text-align: center;">
    <div style="display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; align-items: center;">
      <span style="padding: 8px 14px; border-radius: 999px; background: {BLUE}; color: rgb(255, 252, 241); font-size: 12px; font-weight: 500;">{sc(a["category"])}</span>
      <span style="font-size: 12.5px;">{sc(f"{minutes} min de lecture")}</span>
    </div>
    <h1 style="margin: 0px; max-width: 1000px; font-size: clamp(34px, 4.6vw, 64px); font-weight: 500; letter-spacing: -0.05em; line-height: 1.04; text-wrap: balance;">{h1}</h1>
    <div style="display: flex; align-items: center; gap: 10px; font-size: 13px;">
      <span style="width: 34px; height: 34px; border-radius: 999px; background: {YELLOW}; color: {BLUE}; display: flex; align-items: center; justify-content: center; font-weight: 600;">S</span>
      <span style="font-weight: 500;">{sc("Servane Orinel")}</span><span>· {sc(date_fr(a["date"]))}</span>
    </div>
  </header>
  <div style="padding: 0px clamp(12px, 1.7vw, 24px);"><img src="{attr(a["image"])}" alt="{attr(a["image_alt"])}" width="1400" height="583" style="display: block; width: 100%; max-height: 560px; aspect-ratio: 2.4 / 1; object-fit: cover; border-radius: 44px;" fetchpriority="high" decoding="async"></div>
  <div style="display: flex; flex-wrap: wrap; gap: clamp(24px, 4vw, 64px); padding: clamp(36px, 5vw, 64px) clamp(20px, 4vw, 48px); align-items: flex-start;">
    <aside style="flex: 1 1 240px; max-width: 320px; position: sticky; top: 20px; display: flex; flex-direction: column; gap: 14px; min-width: 0px;">
      <nav aria-label="Sommaire" style="padding: 22px; border-radius: 28px; background: rgb(255, 255, 255); display: flex; flex-direction: column; gap: 8px;">
        <div style="display: flex; align-items: center; gap: 8px; font-size: 11px; font-weight: 600; letter-spacing: 0.3em; text-transform: uppercase; color: {BLUE}; margin-bottom: 6px;"><span style="width: 9px; height: 9px; border-radius: 999px; background: {YELLOW}; border: 1.5px solid {BLUE};"></span>Sommaire</div>
        {toc_html}
      </nav>
      <div style="padding: 22px; border-radius: 28px; background: {BLUE}; color: rgb(255, 252, 241); display: flex; flex-direction: column; gap: 14px;">
        <p style="margin: 0px; font-size: 16px; font-weight: 500; letter-spacing: -0.02em;">Réservez votre soin chez Haïko</p>
        <a href="https://www.planity.com/haiko-13006-marseille" target="_blank" rel="noopener" style="align-self: flex-start; padding: 11px 18px; border-radius: 999px; background: {YELLOW}; color: {BLUE}; font-size: 10.5px; font-weight: 600; letter-spacing: 0.22em; text-transform: uppercase; text-decoration: none;">Réservation</a>
      </div>
    </aside>
    <div style="flex: 999 1 520px; min-width: 0px; max-width: 780px; display: flex; flex-direction: column; gap: 16px;">
        {contenu}
        {faq}
      <div style="margin-top: 28px; padding: 20px 22px; border-radius: 28px; background: rgb(255, 255, 255); display: flex; align-items: center; gap: 16px;">
        <span style="flex: 0 0 auto; width: 52px; height: 52px; border-radius: 999px; background: {YELLOW}; color: {BLUE}; display: flex; align-items: center; justify-content: center; font-size: 18px; font-weight: 600;">S</span>
        <div style="display: flex; flex-direction: column; gap: 2px;"><span style="font-size: 15px; font-weight: 500;">{sc("Servane Orinel")}</span><span style="font-size: 13px; font-weight: 300;">Fondatrice du Centre Haïko, facialiste experte en soins avancés de la peau</span></div>
      </div>
    </div>
  </div></article>'''

    cartes = "".join(
        f'''
      <a href="/post/{attr(r["slug"])}" style="display: flex; flex-direction: column; gap: 14px; padding: 10px 10px 20px; border-radius: 32px; background: rgb(255, 255, 255); color: rgb(0, 0, 0); text-decoration: none;">
        <img src="{attr(r["img"])}" alt="{attr(r["alt"])}" width="400" height="250" style="display: block; width: 100%; aspect-ratio: 1.6 / 1; object-fit: cover; border-radius: 24px;" loading="lazy" decoding="async">
        <span style="padding: 0px 10px; font-size: 11px; font-weight: 600; letter-spacing: 0.24em; text-transform: uppercase; color: {BLUE};">{sc(r["date_txt"])}</span>
        <span style="padding: 0px 10px; font-size: 16px; font-weight: 500; line-height: 1.35;">{sc(r["title"])}</span>
      </a>''' for r in recents)

    # --- corps : remplace l'article et la grille « Posts récents »
    s = g.index("<main><article>")
    e = g.index("</article>", s) + len("</article>")
    out = g[:s] + article + g[e:]
    i = out.index("Posts récents")
    gs = out.index('<div style="display: grid;', i)
    ge = out.index("</section>", gs)
    grid_open_end = out.index(">", gs) + 1
    out = out[:grid_open_end] + cartes + "\n  </div>\n" + out[ge:]

    # --- en-tête
    def sub(pat, rep):
        nonlocal out
        if rep is None:  # fil d'Ariane visible
            fn = lambda m: m.group(1) + sc(titre) + m.group(2)
        else:
            fn = lambda m: rep
        new, n = re.subn(pat, fn, out, count=1, flags=re.S)
        if n != 1:
            sys.exit(f"Gabarit : balise introuvable {pat}")
        out = new

    sub(r'(<li aria-current="page"[^>]*>)<span class="sc-interp">.*?</span>(</li>)',
        None)
    sub(r"<title>.*?</title>", f"<title>{esc(a['seo_title'])}</title>")
    sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{attr(a["meta"])}">')
    sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">')
    sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{attr(a["seo_title"])}">')
    sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{attr(a["meta"])}">')
    sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">')
    sub(r'<meta property="og:image" content="[^"]*">', f'<meta property="og:image" content="{img_abs}">')

    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', out, re.S)
    data = json.loads(m.group(1))
    salon = next((n for n in data["@graph"] if n.get("@type") == "BeautySalon"), None)
    iso = f"{a['date']}T08:00:00+01:00"
    graph = [
        {"@type": "BlogPosting", "headline": titre, "description": a["meta"], "datePublished": iso,
         "dateModified": iso, "inLanguage": "fr-FR", "mainEntityOfPage": url, "image": img_abs,
         "keywords": a["keyword"],
         "author": {"@type": "Person", "name": "Servane Orinel",
                    "jobTitle": "Fondatrice et facialiste, Centre Haïko", "url": f"{DOMAIN}/a-propos"},
         "publisher": {"@id": f"{DOMAIN}/#centre"}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Accueil", "item": f"{DOMAIN}/"},
            {"@type": "ListItem", "position": 2, "name": "Blog", "item": f"{DOMAIN}/blog"},
            {"@type": "ListItem", "position": 3, "name": titre, "item": url}]},
        {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": plain(r)}}
            for q, r in a["faq"]]},
    ]
    if salon:
        graph.append(salon)
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
    out = out[:m.start(1)] + ld.replace("</", "<\\/") + out[m.end(1):]
    return out


# ---------------------------------------------------------------- blog.html
def carte_grille(c):
    return f'''
      <article data-cat="{attr(c["cat"])}" style="border-radius: 32px; background: rgb(255, 255, 255); padding: 10px 10px 22px; display: flex; flex-direction: column; gap: 14px;">
        <a href="/post/{attr(c["slug"])}" style="position: relative; display: block;"><img src="{attr(c["img"])}" alt="{attr(c["alt"])}" width="400" height="250" style="display: block; width: 100%; aspect-ratio: 1.6 / 1; object-fit: cover; border-radius: 24px;" loading="lazy" decoding="async"><span style="position: absolute; top: 12px; left: 12px; padding: 6px 12px; border-radius: 999px; background: rgba(255, 252, 241, 0.62); backdrop-filter: blur(18px); border: 1px solid rgb(255, 255, 255); font-size: 12px; color: {BLUE};">{sc(c["cat"])}</span></a>
        <span style="padding: 0px 10px; font-size: 11px; font-weight: 600; letter-spacing: 0.24em; text-transform: uppercase; color: {BLUE};">{sc(c["date_txt"])}</span>
        <h2 style="margin: 0px; padding: 0px 10px; font-size: 18px; font-weight: 500; letter-spacing: -0.02em; line-height: 1.35;"><a href="/post/{attr(c["slug"])}" style="color: rgb(0, 0, 0); text-decoration: none;">{sc(c["title"])}</a></h2>
        <a href="/post/{attr(c["slug"])}" style="margin-top: auto; padding: 0px 10px; display: flex; align-items: center; gap: 8px; font-size: 10.5px; font-weight: 600; letter-spacing: 0.22em; text-transform: uppercase; color: rgb(0, 0, 0); text-decoration: none;">Lire <span style="width: 24px; height: 24px; border-radius: 999px; background: {YELLOW}; color: {BLUE}; display: flex; align-items: center; justify-content: center;">→</span></a>
      </article>'''


def une_html(c):
    return f'''<section style="margin: 0px clamp(12px, 1.7vw, 24px); border-radius: 44px; background: {BLUE}; color: rgb(255, 252, 241); padding: 20px; display: flex; flex-wrap: wrap; align-items: center; gap: clamp(24px, 3vw, 40px);">
      <img src="{attr(c["img"])}" alt="{attr(c["alt"])}" width="760" height="480" style="flex: 1 1 420px; min-width: 0px; width: 100%; aspect-ratio: 1.6 / 1; object-fit: cover; border-radius: 32px; display: block;" fetchpriority="high" decoding="async">
      <div style="flex: 1 1 360px; display: flex; flex-direction: column; gap: 22px; padding: clamp(4px, 2vw, 24px);">
        <div style="display: flex; flex-wrap: wrap; gap: 8px;"><span style="padding: 7px 14px; border-radius: 999px; background: rgb(201, 204, 255); color: {BLUE}; font-size: 12px; font-weight: 600;">À la une</span><span style="padding: 7px 14px; border-radius: 999px; background: rgba(255, 252, 241, 0.12); border: 1px solid rgba(255, 252, 241, 0.32); font-size: 12px;">{sc(c["cat"])} · {sc(c["date_txt"])}</span></div>
        <h2 style="margin: 0px; font-size: clamp(28px, 3.2vw, 44px); font-weight: 500; letter-spacing: -0.045em; line-height: 1.08;">{sc(c["title"])}</h2>
        <a href="/post/{attr(c["slug"])}" style="align-self: flex-start; padding: 16px 28px; border-radius: 999px; background: {YELLOW}; color: {BLUE}; font-size: 11.5px; font-weight: 600; letter-spacing: 0.22em; text-transform: uppercase; text-decoration: none;">Lire l'article →</a>
      </div>
    </section>'''


def txt(fragment):
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def lire_blog(b):
    """Renvoie (une, cartes) lues dans blog.html."""
    m = re.search(r'<section style="margin: 0px clamp\(12px, 1\.7vw, 24px\); border-radius: 44px;.*?</section>', b, re.S)
    une = None
    if m and "À la une" in m.group(0):
        s = m.group(0)
        img = re.search(r'<img src="([^"]+)" alt="([^"]*)"', s)
        meta = re.findall(r'<span class="sc-interp">([^<]*)</span>', s)
        une = {"slug": re.search(r'href="/post/([^"]+)"', s).group(1),
               "img": img.group(1), "alt": html.unescape(img.group(2)),
               "cat": html.unescape(meta[0]), "date_txt": html.unescape(meta[1]),
               "title": txt(re.search(r"<h2[^>]*>(.*?)</h2>", s, re.S).group(1)),
               "_span": m.span()}
    cartes = []
    for mm in re.finditer(r'\n\s*<article data-cat="([^"]+)".*?</article>', b, re.S):
        s = mm.group(0)
        img = re.search(r'<img src="([^"]+)" alt="([^"]*)"', s)
        cartes.append({"slug": re.search(r'href="/post/([^"]+)"', s).group(1),
                       "img": img.group(1), "alt": html.unescape(img.group(2)),
                       "cat": html.unescape(mm.group(1)),
                       "date_txt": txt(re.findall(r'<span style="padding: 0px 10px; font-size: 11px;[^>]*>(.*?)</span>\s*<h2', s, re.S)[0]),
                       "title": txt(re.search(r"<h2[^>]*>(.*?)</h2>", s, re.S).group(1)),
                       "_span": mm.span()})
    return une, cartes


def date_key(date_txt):
    try:
        j, m, a = date_txt.split()
        j = j.replace("er", "")
        return f"{a}-{MOIS.index(m.lower()) + 1:02d}-{int(j):02d}"
    except Exception:
        return "0000-00-00"


def maj_blog(site, arts):
    p = site / "blog.html"
    b = p.read_text(encoding="utf-8")
    une, cartes = lire_blog(b)
    if not une or not cartes:
        sys.exit("blog.html : section « À la une » ou grille d'articles introuvable")
    tous = {}
    for c in cartes + [une]:
        c = dict(c)
        c.pop("_span", None)
        c["key"] = date_key(c["date_txt"])
        tous[c["slug"]] = c
    for a in arts:
        tous[a["slug"]] = {"slug": a["slug"], "img": a["image"], "alt": a["image_alt"],
                           "cat": a["category"], "date_txt": date_fr(a["date"]),
                           "title": a["title"], "key": a["date"]}
    ordre = sorted(tous.values(), key=lambda c: c["key"], reverse=True)
    nouvelle_une, reste = ordre[0], ordre[1:]
    # garde l'ordre existant de la grille, en insérant les nouveaux à leur place (date)
    grille_slugs = [c["slug"] for c in cartes if c["slug"] != nouvelle_une["slug"]]
    for c in reste:
        if c["slug"] not in grille_slugs:
            idx = 0
            while idx < len(grille_slugs) and tous[grille_slugs[idx]]["key"] >= c["key"]:
                idx += 1
            grille_slugs.insert(idx, c["slug"])
    grille = "".join(carte_grille(tous[s]) for s in grille_slugs)
    # remplace la grille (de la 1re à la dernière carte), puis la « une »
    gs, ge = cartes[0]["_span"][0], cartes[-1]["_span"][1]
    b = b[:gs] + grille + b[ge:]
    us, ue = une["_span"]
    b = b[:us] + une_html(nouvelle_une) + b[ue:]
    p.write_text(b, encoding="utf-8")
    return [nouvelle_une] + [tous[s] for s in grille_slugs]


def maj_sitemap(site, arts):
    p = site / "sitemap.xml"
    x = p.read_text(encoding="utf-8")
    for a in arts:
        loc = f"{DOMAIN}/post/{a['slug']}"
        ligne = f"  <url><loc>{loc}</loc><lastmod>{a['date']}</lastmod><priority>0.6</priority></url>\n"
        if f"<loc>{loc}</loc>" in x:
            x = re.sub(rf"  <url><loc>{re.escape(loc)}</loc>.*?</url>\n", lambda m: ligne, x)
        else:
            x = x.replace("</urlset>", ligne + "</urlset>")
    blog = f"{DOMAIN}/blog"
    last = max(a["date"] for a in arts)
    x = re.sub(rf"(<url><loc>{re.escape(blog)}</loc><lastmod>)[^<]*", lambda m: m.group(1) + last, x)
    p.write_text(x, encoding="utf-8")


def controle(a, page):
    mots = nb_mots(a)
    h1 = page.count("<h1")
    gras = re.findall(r"\*\*([^*]+)\*\*", json.dumps(a["body"], ensure_ascii=False))
    liens = re.findall(r"\]\(([^)]+)\)", json.dumps(a["body"], ensure_ascii=False))
    internes = [u for u in liens if not u.startswith("http") or "centrehaiko.com" in u]
    externes = [u for u in liens if u not in internes]
    n_titres = sum(1 for b in a["body"] if b[0] in ("h2", "h3"))
    imgs = sum(1 for b in a["body"] if b[0] == "img")
    kw = a["keyword"].lower()
    print(f"\n== {a['slug']}")
    print(f"   mots : {mots} (cible 1500-1800) | titres H2/H3 : {n_titres} | images dans le texte : {imgs}")
    print(f"   seo_title : {len(a['seo_title'])} car. (40-65) | meta : {len(a['meta'])} car. (130-160) | H1 : {h1}")
    print(f"   gras : {len(gras)} {gras} | liens internes : {len(internes)} | externes : {len(externes)} | FAQ : {len(a['faq'])}")
    pb = []
    if not 40 <= len(a["seo_title"]) <= 65: pb.append("longueur seo_title")
    if not 130 <= len(a["meta"]) <= 160: pb.append("longueur meta")
    if kw not in a["title"].lower(): pb.append("mot-clé absent du titre")
    if kw not in a["seo_title"].lower(): pb.append("mot-clé absent du seo_title")
    if kw not in a["meta"].lower(): pb.append("mot-clé absent de la meta")
    if slugify(a["slug"]) != a["slug"]: pb.append("slug non normalisé")
    if mots < 1000: pb.append("moins de 1000 mots")
    if n_titres < 4: pb.append("moins de 4 titres")
    if h1 != 1: pb.append("H1 non unique")
    if any(len(g.split()) >= 5 for g in gras) or len(set(gras)) != len(gras): pb.append("gras trop long ou en double")
    if not 2 <= len(internes) <= 4: pb.append("liens internes (2 à 3)")
    if not 2 <= len(externes) <= 4: pb.append("liens externes (2 à 3)")
    if not 4 <= len(a["faq"]) <= 5: pb.append("FAQ (4 à 5 questions)")
    for b in a["body"]:
        if b[0] == "h3" and b is a["body"][0]: pb.append("H3 avant tout H2")
    if re.search(r"\bclinique\b", json.dumps(a, ensure_ascii=False, default=str), re.I): pb.append("mot « clinique » interdit")
    print("   ⚠️ " + " ; ".join(pb) if pb else "   ✅ checklist OK")
    return pb


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    site = Path(sys.argv[1])
    paths = sorted(Path(p) for p in sys.argv[2:] if p.endswith(".py"))
    arts = charger(paths)
    if not arts:
        print("Aucun article à générer.")
        return
    for a in arts:
        for src in [a["image"]] + [b[1] for b in a["body"] if b[0] == "img"]:
            if not (site / src.lstrip("/")).exists():
                sys.exit(f"{a['_src']} : image introuvable {src}")
    slugs = {a["slug"] for a in arts}
    gabarit = None
    for gname in GABARITS + sorted(p.name for p in (site / "post").glob("*.html")):
        if gname.replace(".html", "") in slugs:
            continue
        gp = site / "post" / gname
        if gp.exists() and "<main><article>" in gp.read_text(encoding="utf-8") and "Posts récents" in gp.read_text(encoding="utf-8"):
            gabarit = gp.read_text(encoding="utf-8")
            break
    if not gabarit:
        sys.exit("Aucun article existant utilisable comme gabarit dans site/post/")

    liste = maj_blog(site, arts)
    maj_sitemap(site, arts)
    problemes = 0
    for a in arts:
        recents = [c for c in liste if c["slug"] != a["slug"]][:3]
        page = article_html(a, site, gabarit, recents)
        (site / "post" / f"{a['slug']}.html").write_text(page, encoding="utf-8")
        problemes += len(controle(a, page))
    print(f"\n{len(arts)} article(s) générés, blog.html et sitemap.xml à jour.")
    if problemes:
        print("Des points de la checklist sont à corriger (voir ⚠️ ci-dessus).")


if __name__ == "__main__":
    main()
