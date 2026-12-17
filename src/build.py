#!/usr/bin/env python3
"""Gera o site estático da CSC em 7 idiomas, mais os dossiês (em português) de src/dossies.
Uso: python3 src/build.py [saida] [--preview]   (saída padrão: docs/, publicada pelo GitHub Pages)
Só usa a biblioteca padrão do Python.
--preview: links terminam em index.html (para hospedagens que não abrem pastas)."""
import html, json, importlib, math, os, re, shutil, sys, urllib.parse
from pathlib import Path

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC))
import data as D

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else SRC.parent / "docs"
PREVIEW = "--preview" in sys.argv
BASE = D.BASE_URL.rstrip("/")
if os.environ.get("LANGS"):
    D.LANGS = os.environ["LANGS"].split(",")
L = {lg: importlib.import_module(f"i18n.{lg}") for lg in D.LANGS}
import tech_pt_en_es as _T1, tech_de_ar_zh_ja as _T2
TECH = {**_T1.TECH, **_T2.TECH}
for _lg, _ui in {**_T1.UI, **_T2.UI}.items():
    if _lg in L:
        L[_lg].UI.update(_ui)
for _slug, _rows in TECH["pt"].items():   # mesma quantidade de linhas em todos os idiomas
    for _lg in L:
        assert len(TECH[_lg][_slug]) == len(_rows), (_lg, _slug)
AS = {a["slug"]: a for a in D.ASSETS}
esc = lambda s: html.escape(str(s), quote=True)

# ---------------------------------------------------------------- números
SEP = {"pt": (".", ","), "es": (".", ","), "de": (".", ","), "en": (",", "."), "ar": (",", "."), "zh": (",", "."), "ja": (",", ".")}

def num(v, dec, lg):
    th, dc = SEP[lg]
    s = f"{v:,.{dec}f}"
    return s.replace(",", "\0").replace(".", dc).replace("\0", th)

def mnum(m, lg):
    """milhões com no máximo 1 casa, sem ,0"""
    dec = 0 if abs(m - round(m)) < 1e-9 else 1
    return num(m, dec, lg)

def unit(u, lg):
    return L[lg].UNITS.get(u, u)

RANGE = {"pt": "{a} a {b}", "es": "{a} a {b}", "de": "{a} bis {b}", "en": "{a} to {b}", "ar": "{a} إلى {b}", "zh": "{a}～{b}", "ja": "{a}～{b}"}

def fact_value(spec, lg):
    """devolve (valor, unidade, extra)"""
    t = spec[0]
    if t == "n":
        return num(spec[1], spec[2], lg), unit(spec[3], lg), ""
    if t == "approx":
        return "≈ " + num(spec[1], spec[2], lg), unit(spec[3], lg), ""
    if t == "r":
        return RANGE[lg].format(a=num(spec[1], 0, lg), b=num(spec[2], 0, lg)), unit(spec[3], lg), ""
    if t == "le":
        return "≤ " + num(spec[1], 0, lg), unit(spec[2], lg), ""
    if t == "yrs":
        return RANGE[lg].format(a=spec[1], b=spec[2]), "", ""
    if t == "frac":
        return f"{spec[1]}/{spec[2]}", "", ""
    if t == "txt":
        return spec[1].replace("–", "-") if lg in ("zh", "ja") else spec[1], "", ""
    if t == "money_brl":
        return money_short(spec[1], "brl", lg), "", "≈ " + money_short(D.usd_from_brl(spec[1]), "usd", lg)
    raise ValueError(spec)

# ---------------------------------------------------------------- dinheiro
# valores sempre em milhões; acima de 1.000 mi vira bilhão (zh/ja: acima de 100 mi vira 亿/億)
def _scale(m, lg):
    """(valor na unidade, chave da unidade)"""
    if lg in ("zh", "ja"):
        return (m / 100, "yi") if m >= 100 else (m * 100, "wan")
    if lg == "es":
        return m, "mi"
    return (m / 1000, "bi") if m >= 1000 else (m, "mi")

WORDS = {  # (singular, plural, curto)
    "pt": {"mi": ("milhão", "milhões", "mi"), "bi": ("bilhão", "bilhões", "bi")},
    "es": {"mi": ("millón", "millones", "M")},
    "en": {"mi": ("million", "million", "M"), "bi": ("billion", "billion", "B")},
    "de": {"mi": ("Million", "Millionen", "Mio."), "bi": ("Milliarde", "Milliarden", "Mrd.")},
    "ar": {"mi": ("مليون", "مليون", "مليون"), "bi": ("مليار", "مليار", "مليار")},
    "zh": {"wan": ("万", "万", "万"), "yi": ("亿", "亿", "亿")},
    "ja": {"wan": ("万", "万", "万"), "yi": ("億", "億", "億")},
}
CUR = {
    "pt": {"brl": "R$", "usd": "US$"}, "es": {"brl": "R$", "usd": "US$"}, "en": {"brl": "R$", "usd": "US$"},
    "de": {"brl": ("Reais", "R$"), "usd": ("US-Dollar", "US$")},
    "ar": {"brl": ("ريال برازيلي", "ريال"), "usd": ("دولار أمريكي", "دولار")},
    "zh": {"brl": ("巴西雷亚尔", "雷亚尔"), "usd": ("美元", "美元")},
    "ja": {"brl": ("ブラジルレアル", "レアル"), "usd": ("米ドル", "ドル")},
}
RANGE_MONEY = {"pt": "{a} a {b}", "es": "{a} a {b}", "en": "{a} to {b}", "de": "{a} bis {b}", "ar": "{a} إلى {b}", "zh": "{a}至{b}", "ja": "{a}～{b}"}

def _n(v, lg, unit):
    if unit == "wan":
        return num(round(v), 0, lg)
    return mnum(v, lg)

def money(lo, cur, lg, short=False, hi=None):
    """Valor (ou faixa lo..hi) em milhões, por extenso ou curto, no idioma."""
    top = hi if hi is not None else lo
    v_top, unit = _scale(top, lg)
    k = 1 / 1000 if unit == "bi" else (1 / 100 if unit == "yi" else (100 if unit == "wan" else 1))
    nt = _n(top * k, lg, unit)
    sing, plur, sh = WORDS[lg][unit]
    if lg in ("zh", "ja"):
        word = CUR[lg][cur][1 if short else 0]
        a = _n(lo * k, lg, unit) + sing
        b = nt + sing
        return (RANGE_MONEY[lg].format(a=a, b=b) if hi is not None else b) + word
    nums = RANGE_MONEY[lg].format(a=_n(lo * k, lg, unit), b=nt) if hi is not None else nt
    if lg in ("pt", "es", "en"):
        sym = CUR[lg][cur]
        if short:
            return f"{sym} {nums}{sh}" if lg == "en" else f"{sym} {nums} {sh}"
        w = sing if (top * k) < 2 and lg == "pt" else (sing if lg == "es" and top * k == 1 else plur)
        return f"{sym} {nums} {w}"
    if lg == "de":
        if short:
            return f"{nums} {sh} {CUR['de'][cur][1]}"
        return f"{nums} {sing if top * k == 1 else plur} {CUR['de'][cur][0]}"
    if lg == "ar":
        return f"{nums} {sing} {CUR['ar'][cur][1 if short else 0]}"

def money_full(m, cur, lg):
    return money(m, cur, lg)

def money_short(m, cur, lg):
    return money(m, cur, lg, short=True)

APPROX = {"pt": "≈ {}", "en": "≈ {}", "es": "≈ {}", "de": "≈ {}", "ar": "≈ {}", "zh": "约{}", "ja": "約{}"}

def usd_value(a):
    """Preço em milhões de US$: número, (mín, máx) ou None."""
    p = a["price"]
    if not p:
        return None
    if "usd_range" in p:
        return tuple(p["usd_range"])
    return p["usd"] if "usd" in p else D.usd_from_brl(p["brl"])

def price_parts(a, lg):
    """(principal, linha em dólar ou '', nota) ou None"""
    p = a["price"]
    if not p:
        return None
    note = L[lg].A[a["slug"]].get("price_note", "")
    if "usd_range" in p:
        lo, hi = p["usd_range"]
        return money(lo, "usd", lg, hi=hi), "", note
    if "usd" in p:
        return money_full(p["usd"], "usd", lg), "", note
    usd = D.usd_from_brl(p["brl"])
    return money_full(p["brl"], "brl", lg), APPROX[lg].format(money_full(usd, "usd", lg)), note

def price_short(a, lg):
    p = a["price"]
    if not p:
        return L[lg].UI["on_request"], ""
    if "usd_range" in p:
        lo, hi = p["usd_range"]
        return money(lo, "usd", lg, short=True, hi=hi), ""
    if "usd" in p:
        return money_short(p["usd"], "usd", lg), ""
    return money_short(p["brl"], "brl", lg), APPROX[lg].format(money_short(D.usd_from_brl(p["brl"]), "usd", lg))

# ---------------------------------------------------------------- caminhos
def home_path(lg):
    return f"{lg}/"

def asset_path(lg, slug):
    return f"{lg}/{slug}/"

def rel(path, depth):
    r = "../" * depth + path
    if PREVIEW and (r.endswith("/") or r == ""):
        r += "index.html"
    return r or "./"

def absu(path):
    return f"{BASE}/{path}"

# ---------------------------------------------------------------- ícones
ICON = {
 "pin": '<svg class="ui" aria-hidden="true" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21s-6.5-5.8-6.5-11.2a6.5 6.5 0 0 1 13 0C18.5 15.2 12 21 12 21z"/><circle cx="12" cy="9.8" r="2.3"/></g></svg>',
 "arrow": '<svg class="ui flip" aria-hidden="true" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></g></svg>',
 "person": '<svg class="ui" aria-hidden="true" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="4"/><path d="M4.5 21c1.4-3.8 4.2-5.8 7.5-5.8s6.1 2 7.5 5.8"/></g></svg>',
 "phone": '<svg class="ui" aria-hidden="true" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5.5 3.5h3.6l1.8 4.6-2.4 1.6a11 11 0 0 0 5.8 5.8l1.6-2.4 4.6 1.8v3.6a2 2 0 0 1-2.2 2A16.5 16.5 0 0 1 3.5 5.7a2 2 0 0 1 2-2.2z"/></g></svg>',
 "mail": '<svg class="ui" aria-hidden="true" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3.5 7 8.5 6 8.5-6"/></g></svg>',
 "lock": '<svg class="ui" aria-hidden="true" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8.5 11V8a3.5 3.5 0 0 1 7 0v3"/></g></svg>',
 "doc": '<svg class="ui" aria-hidden="true" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 12h6M9 16h6"/></g></svg>',
 "globe": '<svg class="ui" aria-hidden="true" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z"/></g></svg>',
}
SUBST_ICON = {
 "au": '<svg class="ic" viewBox="0 0 64 64" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"><path d="M7 26 C10 38 22 50 32 50 C42 50 54 38 57 26" fill="currentColor" fill-opacity=".14"/><ellipse cx="32" cy="26" rx="25" ry="7.5" class="pf"/><path d="M17 28 Q24 31 31 30" stroke-opacity=".45"/><path d="M36 22.5 Q42 21.5 47 23" stroke-opacity=".45"/><circle cx="28" cy="26" r="2.4" fill="currentColor" stroke="none"/><circle cx="35" cy="28" r="1.7" fill="currentColor" stroke="none"/><circle cx="39.5" cy="25" r="1.3" fill="currentColor" stroke="none"/><circle cx="32" cy="23.6" r="1" fill="currentColor" stroke="none"/><path d="M52 6 V14 M48 10 H56"/></g></svg>',
 "fe": '<svg class="ic" viewBox="0 0 64 64" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"><path d="M4 54 L22 22 L30 34 L38 20 L60 54 Z" fill="currentColor" fill-opacity=".14"/><path d="M10 46 H53.5" stroke-opacity=".55"/><path d="M14 38 H48.5" stroke-opacity=".55" stroke-dasharray="5 3"/><path d="M18.5 30 H26.5 M33 30 H43.5" stroke-opacity=".55"/><path d="M2 54 H62"/></g></svg>',
 "mn": '<svg class="ic" viewBox="0 0 64 64" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"><path d="M32 8 L50 18 L50 38 L32 48 L14 38 L14 18 Z" fill="currentColor" fill-opacity=".14"/><path d="M32 18 L41 23 L41 33 L32 38 L23 33 L23 23 Z" fill="currentColor" fill-opacity=".32"/><path d="M32 8 V18 M50 18 L41 23 M50 38 L41 33 M32 48 V38 M14 38 L23 33 M14 18 L23 23" stroke-opacity=".6"/><path d="M4 56 H60"/></g></svg>',
 "ru": '<svg class="ic" viewBox="0 0 64 64" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"><circle cx="48" cy="15" r="5.5" fill="currentColor" fill-opacity=".2"/><path d="M2 44 Q16 30 30 38 Q42 30 62 36 V58 H2 Z" fill="currentColor" fill-opacity=".1" stroke-opacity=".6"/><path d="M2 58 V49 Q24 41 44 48 Q54 51 62 48 V58 Z" fill="currentColor" fill-opacity=".24"/><path d="M20 41 V32"/><circle cx="20" cy="26" r="6.5" fill="currentColor" fill-opacity=".28"/><path d="M40 44 V38.5 M46 44.5 V39 M52 45 V39.5 M38 40.5 H54" stroke-width="1.6" stroke-opacity=".75"/><path d="M2 58 H62"/></g></svg>',
}

LOGO_SVG = ('<svg class="logo" viewBox="42 0 1102 370" role="img" aria-label="CSC">'
            '<path class="l" d="M62 160H198V350H62V312H160V198H62Z M214 160H350V198H252V236H350V350H214V312H312V274H214Z M366 160H502V198H404V312H502V350H366Z"/>'
            '<polygon fill="#8C8E93" points="537,350 697,91 771,143 803,106 900,250 900,350"/>'
            '<polygon fill="#A9682B" points="724,350 924,17 1124,350"/>'
            '<rect x="724" y="353" width="400" height="4" fill="#E1B93F"/></svg>')

def tiles(a, lg="en"):
    out = []
    for s in a["tiles"]:
        if s == "REE":
            out.append(f'<span class="tile wide"><i>57-71</i><b>{"ETR" if lg in ("pt", "es") else "SEE" if lg == "de" else "REE"}</b></span>')
        else:
            out.append(f'<span class="tile"><i>{D.ELEMENTS[s]}</i><b>{s}</b></span>')
    return f'<div class="tiles" aria-hidden="true">{"".join(out)}</div>' if out else ""

# ---------------------------------------------------------------- mapa
def build_map_geo():
    """Lê os contornos já projetados de map_geo.json (gerado por tools/make_map_geo.py)."""
    g = json.loads((SRC / "map_geo.json").read_text(encoding="utf-8"))
    def proj(x, y):
        return (x - g["lon0"]) * g["sx"], (g["lat0"] - y) * g["sy"]
    return g["neighbors"], g["brazil"], proj

GEO = None

def map_svg(lg, depth, current=None):
    global GEO
    if GEO is None:
        GEO = build_map_geo()
    nb, br, proj = GEO
    ui = L[lg].UI
    mg = [a for a in D.ASSETS if a["state"] == "MG"]
    mg.sort(key=lambda a: -a["lat"])
    badge = {a["slug"]: (376, 214 + i * 27) for i, a in enumerate(mg)}
    side = {"trairao": "start", "cavalcante": "end"}
    parts = []
    for a in D.ASSETS:
        x, y = proj(a["lon"], a["lat"])
        name = L[lg].A[a["slug"]]["name"]
        cls = f'mk {a["k"]}' + ("" if current is None else (" on" if a["slug"] == current else " dim"))
        href = rel(asset_path(lg, a["slug"]), depth)
        inner = f"<title>{esc(name)}</title>"
        if a["slug"] in badge:
            bx, by = badge[a["slug"]]
            inner += (f'<path class="ld" d="M{x:.1f} {y:.1f}L{bx-9:.1f} {by:.1f}"/>'
                      f'<circle class="dot" cx="{x:.1f}" cy="{y:.1f}" r="2.8"/>'
                      f'<circle cx="{bx}" cy="{by}" r="11"/><text class="no" x="{bx}" y="{by+4.3:.1f}">{a["num"]}</text>')
        else:
            sd = side[a["slug"]]
            lx = x + 16 if sd == "start" else x - 16
            short = re.sub(r"^(Projeto|Project|Proyecto|Projekt|مشروع)\s+|\s+Project$|项目$|・プロジェクト$", "", name)
            inner += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="11"/><text class="no" x="{x:.1f}" y="{y+4.3:.1f}">{a["num"]}</text>'
                      f'<text class="lb" x="{lx:.1f}" y="{y+4.6:.1f}" text-anchor="{sd}">{esc(short)}</text>')
        parts.append(f'<a href="{href}" class="{cls}">{inner}</a>')
    return (f'<svg class="map" viewBox="0 0 400 380" role="img" aria-label="{esc(ui["map_label"])}">'
            f'<path class="nb" d="{nb}"/><path class="br" d="{br}"/>{"".join(parts)}'
            f'<text class="mg" x="397" y="378">MINAS GERAIS</text></svg>')

def map_keys(lg, depth):
    li = []
    for a in D.ASSETS:
        li.append(f'<li><a href="{rel(asset_path(lg, a["slug"]), depth)}" class="{a["k"]}"><span class="no">{a["num"]}</span>{esc(L[lg].A[a["slug"]]["name"])}</a></li>')
    return f'<ul class="keys">{"".join(li)}</ul>'

# ---------------------------------------------------------------- blocos comuns
FONTS_LATIN = "https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=Public+Sans:wght@400;500;600;700&family=Young+Serif&display=swap"
FONTS_AR = "https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&family=Public+Sans:wght@400;600&family=Young+Serif&display=swap"

def org_ld():
    c = D.CONTACT
    return {
        "@type": "RealEstateAgent", "@id": f"{BASE}/#org", "name": "CSC", "alternateName": "Corretora CSC",
        "url": f"{BASE}/", "logo": f"{BASE}/assets/logo.png", "image": f"{BASE}/assets/og.png",
        "description": L["en"].UI["home_desc"],
        "telephone": c["phone_display"], "email": c["email"], "taxID": c["cnpj"],
        "address": {"@type": "PostalAddress", "streetAddress": c["street"], "addressLocality": c["city"],
                    "addressRegion": c["region"], "addressCountry": c["country"]},
        "areaServed": {"@type": "Country", "name": "Brazil"},
        "knowsLanguage": [D.HREFLANG[x] for x in D.LANGS],
        "contactPoint": {"@type": "ContactPoint", "contactType": "sales", "name": c["person"],
                         "telephone": c["phone_display"], "email": c["email"],
                         "availableLanguage": ["Portuguese", "English", "Spanish"]},
    }

def head(lg, title, desc, path, alts, depth, ld, md=True, og_type="website"):
    pre = "../" * depth
    links = [f'<link rel="canonical" href="{absu(path)}">']
    for x, p in alts.items():
        links.append(f'<link rel="alternate" hreflang="{D.HREFLANG[x] if x != "x-default" else "x-default"}" href="{absu(p)}">')
    if md:
        links.append(f'<link rel="alternate" type="text/markdown" href="index.md" title="Markdown">')
    ogl = "".join(f'<meta property="og:locale:alternate" content="{D.OG_LOCALE[x]}">' for x in D.LANGS if x != lg)
    fonts = FONTS_AR if lg == "ar" else FONTS_LATIN
    return f"""<!DOCTYPE html>
<html lang="{D.HTML_LANG[lg]}" dir="{'rtl' if lg in D.RTL else 'ltr'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index,follow,max-image-preview:large">
{"".join(links)}
<link rel="alternate" type="application/json" href="{absu('portfolio.json')}" title="CSC portfolio (JSON)">
<link rel="icon" href="{pre}favicon.svg" type="image/svg+xml">
<link rel="icon" href="{pre}favicon.png" type="image/png" sizes="64x64">
<link rel="apple-touch-icon" href="{pre}assets/apple-touch-icon.png">
<meta name="theme-color" content="#143A6E">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="CSC">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{absu(path)}">
<meta property="og:image" content="{BASE}/assets/og.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:locale" content="{D.OG_LOCALE[lg]}">{ogl}
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{fonts}">
<link rel="stylesheet" href="{pre}assets/style.css?v={ver('css')}">
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@graph": ld}, ensure_ascii=False)}</script>
</head>"""

def header(lg, depth, alts_rel, anchors_home):
    ui = L[lg].UI
    hp = rel(home_path(lg), depth)
    a = (lambda frag: f"#{frag}") if anchors_home else (lambda frag: f"{hp}#{frag}")
    items = "".join(
        f'<li><a href="{alts_rel[x]}" hreflang="{D.HREFLANG[x]}" lang="{D.HREFLANG[x]}"{" aria-current=true" if x == lg else ""}>{D.NATIVE[x]}<span>{x}</span></a></li>'
        for x in D.LANGS)
    return f"""<body>
<a class="skip" href="#main">{esc(ui['skip'])}</a>
<header class="bar"><div class="wrap">
<a class="brand" href="{hp}">{LOGO_SVG}<small>{esc(ui['brand_desc'])}</small></a>
<nav class="main" aria-label="{esc(ui['nav_assets'])}"><a href="{a('ativos')}">{esc(ui['nav_assets'])}</a><a href="{a('como-funciona')}">{esc(ui['nav_how'])}</a><a href="{a('sobre')}">{esc(ui['nav_about'])}</a><a href="{a('contato')}">{esc(ui['nav_contact'])}</a></nav>
<details class="lang"><summary aria-label="{esc(ui['lang_label'])}">{ICON['globe']}{D.NATIVE[lg]}</summary><ul>{items}</ul></details>
</div></header>
<main id="main">"""

def steps_html(lg):
    li = "".join(f"<li><b>{esc(t)}</b><span>{esc(d)}</span></li>" for t, d in L[lg].UI["steps"])
    return f'<ol class="steps">{li}</ol>'

def contact_html(lg, subject=None):
    ui, c = L[lg].UI, D.CONTACT
    q = "?subject=" + urllib.parse.quote(subject) if subject else ""
    return f"""<section class="contact" id="contato" aria-labelledby="contato-h"><div class="wrap">
<div><h2 id="contato-h">{esc(ui['contact_h2'])}</h2><p class="intro">{esc(ui['contact_p'])}</p></div>
<dl class="ci">
<div><span class="ico">{ICON['person']}</span><span><dt>{esc(ui['c_person'])}</dt><dd>{esc(c['person'])}<br>CSC</dd></span></div>
<div><span class="ico">{ICON['phone']}</span><span><dt>{esc(ui['c_phone'])}</dt><dd><a class="ltr" href="tel:{c['phone_tel']}">{esc(c['phone_display'])}</a></dd><button type="button" data-copy="{esc(c['phone_display'])}" data-done="{esc(ui['copied'])}">{esc(ui['copy'])}</button></span></div>
<div><span class="ico">{ICON['mail']}</span><span><dt>{esc(ui['c_email'])}</dt><dd><a class="ltr" href="mailto:{c['email']}{q}">{esc(c['email'])}</a></dd><button type="button" data-copy="{esc(c['email'])}" data-done="{esc(ui['copied'])}">{esc(ui['copy'])}</button></span></div>
<div><span class="ico">{ICON['pin']}</span><span><dt>{esc(ui['c_address'])}</dt><dd>{esc(c['street'])}<br>{esc(c['city'])}, {esc(c['region'])} · Brasil</dd></span></div>
<p class="nda">{ICON['lock']}{esc(ui['nda_note'])}</p>
</dl>
</div></section>"""

def footer(lg, depth):
    ui, c = L[lg].UI, D.CONTACT
    links = "".join(f'<a href="{rel(asset_path(lg, a["slug"]), depth)}">{esc(L[lg].A[a["slug"]]["name"])}</a>' for a in D.ASSETS)
    return f"""</main>
<footer><div class="wrap">
<nav aria-label="{esc(ui['all_assets'])}">{links}</nav>
<div class="row"><span>CSC · CNPJ <span class="ltr">{c['cnpj']}</span> · {esc(c['city'])}, {esc(c['region'])}</span><span>{esc(ui['updated'])}</span></div>
<p style="margin:0">{esc(ui['disclaimer'])}</p>
</div></footer>
<script src="{'../' * depth}assets/site.js?v={ver('site')}" defer></script>
<script src="{'../' * depth}assets/forms.js?v={ver('forms')}" defer></script>
</body></html>
"""

def mini_facts(a, lg, idx=(0, 1, 2)):
    t = L[lg].A[a["slug"]]
    out = []
    for i in idx:
        v, u, ex = fact_value(a["facts"][i], lg)
        out.append(f'<div><dt>{esc(t["facts"][i])}</dt><dd>{esc(v)}{f"<small>{esc(u)}</small>" if u else ""}</dd></div>')
    return f'<dl class="mini">{"".join(out)}</dl>'

def card(a, lg, depth):
    t, ui = L[lg].A[a["slug"]], L[lg].UI
    p, pu = price_short(a, lg)
    return f"""<a class="card {a['k']}" id="{a['slug']}" data-k="{a['k']}" href="{rel(asset_path(lg, a['slug']), depth)}">
<div class="art">{SUBST_ICON[a['k']]}{tiles(a, lg)}<span class="st">{esc(t['status'])}</span></div>
<div class="body"><p class="cat"><span class="n">{a['num']:02d}</span>{esc(t['cat'])}</p>
<h3>{esc(t['name'])}</h3>
<p class="loc">{ICON['pin']}{esc(t['loc'])}</p>
<p class="lead">{esc(t['lead'])}</p>
{mini_facts(a, lg)}
<p class="pr"><span>{esc(ui['price'])}</span><b>{esc(p)}{f"<small>{esc(pu)}</small>" if pu else ""}</b></p>
<span class="cta">{esc(ui['see_asset'])}{ICON['arrow']}</span></div></a>"""

def truncate(s, n):
    if len(s) <= n:
        return s
    cut = s[:n]
    if " " in cut:
        cut = cut[:cut.rfind(" ")]
    return cut.rstrip(",.;:·") + "…"

def desc_len(lg):
    return 80 if lg in ("zh", "ja") else 158

# ---------------------------------------------------------------- gráfico de faixa de preço
PR_MIN, PR_DEC = 0.5, 4            # escala log de US$ 0,5 mi a US$ 5 bi; cada faixa = uma década
PR_BAND_LABELS = {
    "pt": ["Até US$ 5 mi", "US$ 5 a 50 mi", "US$ 50 a 500 mi", "Acima de US$ 500 mi"],
    "en": ["Up to US$ 5M", "US$ 5M to 50M", "US$ 50M to 500M", "Over US$ 500M"],
    "es": ["Hasta US$ 5 M", "US$ 5 a 50 M", "US$ 50 a 500 M", "Más de US$ 500 M"],
    "de": ["Bis 5 Mio. US$", "5 bis 50 Mio. US$", "50 bis 500 Mio. US$", "Über 500 Mio. US$"],
    "ar": ["حتى 5 ملايين دولار", "5 إلى 50 مليون دولار", "50 إلى 500 مليون دولار", "أكثر من 500 مليون دولار"],
    "zh": ["500万美元以下", "500万～5,000万美元", "5,000万～5亿美元", "5亿美元以上"],
    "ja": ["500万ドル以下", "500万～5,000万ドル", "5,000万～5億ドル", "5億ドル超"],
}

def pr_x(v):
    return max(0.0, min(100.0, (math.log10(v) - math.log10(PR_MIN)) / PR_DEC * 100))

def price_chart(lg, depth):
    ui = L[lg].UI
    bands = PR_BAND_LABELS[lg]
    priced = sorted([a for a in D.ASSETS if usd_value(a) is not None],
                    key=lambda a: usd_value(a)[0] if isinstance(usd_value(a), tuple) else usd_value(a))
    rows = []
    for a in priced:
        t = L[lg].A[a["slug"]]
        v = usd_value(a)
        p, pu = price_short(a, lg)
        txt = p + (f" · {pu}" if pu else "")
        if isinstance(v, tuple):
            x0, x1 = pr_x(v[0]), pr_x(v[1])
            mark = f'<i class="rg" style="left:{x0:.1f}%;width:{x1 - x0:.1f}%"></i>'
            txt += f"（{ui['pr_range']}）" if lg in ("zh", "ja") else f" ({ui['pr_range']})"
            pos, side = f'right:calc({100 - x0:.1f}% + 12px)', "l"
        else:
            x = pr_x(v)
            mark = f'<i class="dt" style="left:{x:.1f}%"></i>'
            pos, side = (f'left:calc({x:.1f}% + 12px)', "r") if x < 52 else (f'right:calc({100 - x:.1f}% + 12px)', "l")
        cat = t["cat"].split(" · ")[0]
        rows.append(f'<li class="{a["k"]}"><a href="{rel(asset_path(lg, a["slug"]), depth)}" title="{esc(t["name"])}: {esc(txt)}">'
                    f'<span class="nm"><b>{esc(t["name"])}</b><small>{esc(cat)} · {esc(t["loc_short"])}</small></span>'
                    f'<span class="trk" dir="ltr">{mark}<span class="v {side}" style="{pos}" dir="{'rtl' if lg in D.RTL else 'ltr'}">{esc(txt)}</span></span></a></li>')
    req = [a for a in D.ASSETS if usd_value(a) is None]
    req_html = ""
    if req:
        links = {"ar": "، ", "zh": "、", "ja": "、"}.get(lg, ", ").join(f'<a href="{rel(asset_path(lg, a["slug"]), depth)}">{esc(L[lg].A[a["slug"]]["name"])}</a>' for a in req)
        req_html = f'<p class="prc-req"><b>{esc(ui["pr_req"])}:</b> {links}</p>'
    tdir = "rtl" if lg in D.RTL else "ltr"
    heads = "".join(f'<span dir="{tdir}">{esc(b)}</span>' for b in bands)
    return f"""<div class="prc" id="faixas" aria-labelledby="prc-h">
<h3 id="prc-h">{esc(ui['pr_h3'])}</h3><p class="prc-p">{esc(ui['pr_p'])}</p>
<div class="prc-chart"><div class="prc-head"><span></span><span class="bands" dir="ltr">{heads}</span></div>
<ol class="prc-rows">{"".join(rows)}</ol></div>
{req_html}<p class="prc-fx">{esc(ui['fx_note'])}</p>
</div>"""

# ---------------------------------------------------------------- páginas
def page_home(lg):
    ui = L[lg].UI
    depth = 1
    path = home_path(lg)
    alts = {x: home_path(x) for x in D.LANGS}
    alts["x-default"] = ""
    alts_rel = {x: rel(home_path(x), depth) for x in D.LANGS}
    items = [{"@type": "ListItem", "position": a["num"], "url": absu(asset_path(lg, a["slug"])),
              "name": L[lg].A[a["slug"]]["name"]} for a in D.ASSETS]
    ld = [org_ld(),
          {"@type": "WebSite", "@id": f"{BASE}/#site", "url": f"{BASE}/", "name": "CSC", "publisher": {"@id": f"{BASE}/#org"},
           "inLanguage": [D.HREFLANG[x] for x in D.LANGS]},
          {"@type": "WebPage", "@id": absu(path), "url": absu(path), "name": ui["home_title"], "description": ui["home_desc"],
           "inLanguage": D.HREFLANG[lg], "isPartOf": {"@id": f"{BASE}/#site"}, "about": {"@id": f"{BASE}/#org"},
           "dateModified": D.UPDATED, "mainEntity": {"@type": "ItemList", "numberOfItems": len(items), "itemListElement": items}}]
    chips = "".join(
        f'<button type="button" data-k="{k}" class="{k if k != "all" else ""}" aria-pressed="{"true" if k == "all" else "false"}">{"" if k == "all" else "<i></i>"}{esc(ui["f_" + k])}</button>'
        for k in ["all", "au", "fe", "mn", "ru"])
    cards = "".join(card(a, lg, depth) for a in D.ASSETS)
    pts = "".join(f"<div><dt>{esc(t)}</dt><dd>{esc(d)}</dd></div>" for t, d in ui["about_pts"])
    farm = num(702.69, 2, lg) + " " + unit("ha", lg)
    body = f"""
<section class="hero" id="inicio"><div class="wrap">
<div>
<p class="kicker">{esc(ui['kicker'])}</p>
<h1><span>{esc(ui['h1_small'])}</span><b>{esc(ui['h1_big'])}</b></h1>
<p class="lead">{esc(ui['hero_lead'])}</p>
<dl class="stats">
<div><dt>{esc(ui['stat_assets'])}</dt><dd>{len(D.ASSETS)}</dd></div>
<div><dt>{esc(ui['stat_states'])}</dt><dd>{len(D.STATES)}</dd></div>
<div><dt>{esc(ui['stat_gold'])}</dt><dd>{sum(1 for x in D.ASSETS if x['k'] == 'au')}</dd></div>
<div><dt>{esc(ui['stat_farm'])}</dt><dd class="sm">{esc(farm)}</dd></div>
</dl>
</div>
<div class="mapbox">{map_svg(lg, depth)}{map_keys(lg, depth)}</div>
</div></section>
<section class="sec" id="ativos" aria-labelledby="ativos-h"><div class="wrap">
<div class="sec-head"><div><h2 id="ativos-h">{esc(ui['assets_h2'])}</h2><p>{esc(ui['assets_p'])} <span id="count" data-one="{esc(ui['count_one'])}" data-many="{esc(ui['count_many'])}">{esc(ui['count_many'].format(n=len(D.ASSETS)))}</span>.</p></div>
<div class="chips" role="group" aria-label="{esc(ui['nav_assets'])}">{chips}</div></div>
<div class="grid">{cards}</div>
{price_chart(lg, depth)}
</div></section>
<section class="sec" id="como-funciona" aria-labelledby="how-h"><div class="wrap">
<div class="sec-head"><div><h2 id="how-h">{esc(ui['how_h2'])}</h2><p>{esc(ui['how_p'])}</p></div></div>
{steps_html(lg)}
</div></section>
<section class="sec about" id="sobre" aria-labelledby="about-h"><div class="wrap">
<div><h2 id="about-h">{esc(ui['about_h2'])}</h2><p>{esc(ui['about_p'])}</p></div>
<dl class="pts">{pts}</dl>
</div></section>
{contact_html(lg)}"""
    return head(lg, ui["home_title"], ui["home_desc"], path, alts, depth, ld) + header(lg, depth, alts_rel, True) + body + footer(lg, depth)

def page_asset(lg, a):
    ui, t = L[lg].UI, L[lg].A[a["slug"]]
    depth = 2
    path = asset_path(lg, a["slug"])
    alts = {x: asset_path(x, a["slug"]) for x in D.LANGS}
    alts["x-default"] = asset_path("en", a["slug"])
    alts_rel = {x: rel(asset_path(x, a["slug"]), depth) for x in D.LANGS}
    title = f"{t['name']} · {t['cat']} | CSC"
    desc = truncate(t["lead"], desc_len(lg))
    props = []
    facts_html = []
    for i, spec in enumerate(a["facts"]):
        v, u, ex = fact_value(spec, lg)
        props.append({"@type": "PropertyValue", "name": t["facts"][i], "value": f"{v} {u}".strip() + (f" ({ex})" if ex else "")})
        facts_html.append(f'<div><dt>{esc(t["facts"][i])}</dt><dd>{esc(v)}{f"<small>{esc(u)}</small>" if u else ""}{f"<em>{esc(ex)}</em>" if ex else ""}</dd></div>')
    product = {"@type": "Product", "@id": absu(path) + "#asset", "name": t["name"], "description": t["lead"],
               "category": t["cat"], "url": absu(path), "image": f"{BASE}/assets/og.png",
               "additionalProperty": props + [{"@type": "PropertyValue", "name": ui["status"], "value": t["status"]}]
                                     + [{"@type": "PropertyValue", "name": k, "value": v} for k, v in TECH[lg].get(a["slug"], [])],
               "brand": {"@id": f"{BASE}/#org"}}
    if a["price"] and "usd_range" in a["price"]:
        lo, hi = a["price"]["usd_range"]
        product["offers"] = {"@type": "AggregateOffer", "lowPrice": str(int(lo * 1_000_000)), "highPrice": str(int(hi * 1_000_000)),
                             "priceCurrency": "USD", "availability": "https://schema.org/InStock", "seller": {"@id": f"{BASE}/#org"}, "url": absu(path)}
    elif a["price"]:
        cur, amt = ("USD", a["price"]["usd"]) if "usd" in a["price"] else ("BRL", a["price"]["brl"])
        product["offers"] = {"@type": "Offer", "price": str(int(round(amt * 1_000_000))), "priceCurrency": cur,
                             "availability": "https://schema.org/InStock", "seller": {"@id": f"{BASE}/#org"}, "url": absu(path)}
    crumbs = {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": ui["home"], "item": absu(home_path(lg))},
        {"@type": "ListItem", "position": 2, "name": ui["nav_assets"], "item": absu(home_path(lg)) + "#ativos"},
        {"@type": "ListItem", "position": 3, "name": t["name"], "item": absu(path)}]}
    page = {"@type": "WebPage", "@id": absu(path), "url": absu(path), "name": title, "description": desc,
            "inLanguage": D.HREFLANG[lg], "isPartOf": {"@id": f"{BASE}/#site"}, "dateModified": D.UPDATED,
            "mainEntity": {"@id": absu(path) + "#asset"}, "breadcrumb": crumbs}
    ld = [org_ld(), page, product]
    pp = price_parts(a, lg)
    if pp:
        main_p, usd_p, note = pp
        pbody = f'<p class="v">{esc(main_p)}</p>' + (f'<p class="u">{esc(usd_p)}</p>' if usd_p else "") + (f'<p class="note">{esc(note)}</p>' if note else "")
        if usd_p:
            pbody += f'<p class="fx">{esc(ui["fx_note"])}</p>'
    else:
        pbody = f'<p class="v">{esc(ui["on_request"])}</p>'
    subj = ui["mail_subject"].format(name=t["name"]) + " (CSC)"
    hp = rel(home_path(lg), depth)
    dossie_href = rel(dossie_path(a["slug"]), depth) + f"?l={lg}"
    alt = f'<p class="alt" lang="pt-BR">{esc(L["pt"].A[a["slug"]]["name"])}</p>' if lg not in ("pt",) and L["pt"].A[a["slug"]]["name"] != t["name"] else ""
    hl = "".join(f"<li>{esc(h)}</li>" for h in t["hl"])
    tech_rows = "".join(f"<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>" for k, v in TECH[lg].get(a["slug"], []))
    others = "".join(
        f'<li><a class="{o["k"]}" href="{rel(asset_path(lg, o["slug"]), depth)}"><small>{o["num"]:02d} · {esc(L[lg].A[o["slug"]]["cat"])}</small><b>{esc(L[lg].A[o["slug"]]["name"])}</b></a></li>'
        for o in D.ASSETS if o["slug"] != a["slug"])
    body = f"""
<nav class="crumbs wrap" aria-label="breadcrumb"><ol><li><a href="{hp}">CSC</a></li><li><a href="{hp}#ativos">{esc(ui['nav_assets'])}</a></li><li aria-current="page">{esc(t['name'])}</li></ol></nav>
<section class="ahead {a['k']}"><div class="wrap">
<div>
<p class="cat"><span class="n">{a['num']:02d}</span>{esc(t['cat'])}</p>
<h1>{esc(t['name'])}</h1>{alt}
<p class="loc">{ICON['pin']}{esc(t['loc'])}</p>
<div class="badges"><span class="badge">{esc(t['status'])}</span>{tiles(a, lg)}</div>
<p class="lead">{esc(t['lead'])}</p>
</div>
<aside class="pbox" aria-label="{esc(ui['price'])}">
<p class="k">{esc(ui['price'])}</p>{pbody}
<div class="btns"><a class="btn dark wide" href="{dossie_href}" data-dossier="{dossie_href}">{ICON['doc']}{esc(ui['dossier_btn'])}</a><a class="btn line" href="#negociar">{ICON['mail']}{esc(ui['negotiate_btn'])}</a><a class="btn line" href="tel:{D.CONTACT['phone_tel']}">{ICON['phone']}{esc(ui['call'])}</a></div>{f'<p class="dl">{esc(ui["dossier_lang_note"])}</p>' if ui["dossier_lang_note"] else ""}
<p class="nda">{ICON['lock']}<span>{esc(ui['nda_note'])}</span></p>
</aside>
</div></section>
<section class="sec {a['k']}" aria-labelledby="facts-h" style="padding-top:0"><div class="wrap">
<h2 id="facts-h">{esc(ui['facts_h2'])}</h2>
<dl class="facts">{"".join(facts_html)}</dl>
</div></section>
<section class="sec {a['k']}"><div class="wrap two">
<div><h2>{esc(ui['hl_h2'])}</h2><ul class="hl">{hl}</ul></div>
<div class="locbox"><h2>{esc(ui['loc_h2'])}</h2><div style="margin-top:18px">{map_svg(lg, depth, current=a['slug'])}</div><p>{esc(t['loc'])}. {esc(ui['loc_note'])}</p></div>
</div></section>
<section class="sec {a['k']}" id="ficha" aria-labelledby="tech-h" style="padding-top:0"><div class="wrap">
<h2 id="tech-h">{esc(ui['tech_h2'])}</h2>
<dl class="tech">{tech_rows}</dl>
<p class="tech-note">{ICON['doc']}<span>{esc(ui['tech_note'])}</span> <a href="{dossie_href}" data-dossier="{dossie_href}">{esc(ui['dossier_btn'])}</a></p>
</div></section>
<section class="sec" id="como-funciona" aria-labelledby="next-h"><div class="wrap">
<h2 id="next-h" style="margin-bottom:18px">{esc(ui['next_h2'])}</h2>{steps_html(lg)}
</div></section>
{neg_html(lg, a)}
<section class="sec" aria-labelledby="others-h"><div class="wrap">
<h2 id="others-h">{esc(ui['others_h2'])}</h2><ul class="others">{others}</ul>
</div></section>
{contact_html(lg, subj)}
{lead_html(lg, a)}"""
    return head(lg, title, desc, path, alts, depth, ld, og_type="product") + header(lg, depth, alts_rel, False) + body + footer(lg, depth)

def dossie_path(slug):
    return f"dossie/{slug}/"

def form_attrs(lg, a):
    return f'data-asset="{esc(L["pt"].A[a["slug"]]["name"])}" data-lang="{lg}"'

HONEY = '<input type="text" name="_honey" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">'

def form_tag(cls, lg, a, extra=""):
    act = f' method="post" action="{esc(D.FORM_ENDPOINT)}"' if D.FORM_ENDPOINT else ""
    return f'<form class="{cls}" {form_attrs(lg, a)} data-slug="{a["slug"]}"{act}{extra} novalidate>'

def lead_html(lg, a):
    ui = L[lg].UI
    note = f'<p class="dl">{esc(ui["dossier_lang_note"])}</p>' if ui["dossier_lang_note"] else ""
    return f"""<dialog class="lead" id="lead" aria-labelledby="lead-h">{form_tag("lf", lg, a)}
<button type="button" class="x" data-close aria-label="{esc(ui['close'])}">&times;</button>
<h2 id="lead-h">{esc(ui['lead_title'])}</h2><p>{esc(ui['lead_text'])}</p>
<label class="f">{esc(ui['email_label'])}<input type="email" name="email" required autocomplete="email" inputmode="email" dir="ltr"></label>
<label class="ck"><input type="checkbox" name="Consentimento" value="sim" required><span>{esc(ui['consent'])}</span></label>
{HONEY}
<p class="err" hidden>{esc(ui['email_invalid'])}</p>
<button type="submit" class="btn dark" data-busy="{esc(ui['sending'])}">{ICON['doc']}{esc(ui['lead_submit'])}</button>{note}
</form></dialog>"""

def neg_html(lg, a):
    ui = L[lg].UI
    return f"""<section class="sec neg" id="negociar" aria-labelledby="neg-h"><div class="wrap two">
<div><h2 id="neg-h">{esc(ui['neg_h2'])}</h2><p>{esc(ui['neg_p'])}</p><p class="nda">{ICON['lock']}<span>{esc(ui['nda_note'])}</span></p></div>
{neg_form(lg, a)}
</div></section>"""

CHOOSER_TXT = {
    "pt": "Jazidas minerais e imóveis rurais à venda no Brasil",
    "en": "Mining assets and rural land for sale in Brazil",
    "es": "Yacimientos minerales y tierras rurales en venta en Brasil",
    "de": "Bergbauprojekte und Agrarflächen in Brasilien zu verkaufen",
    "ar": "أصول تعدينية وأراضٍ ريفية للبيع في البرازيل",
    "zh": "巴西矿产与农村土地出售",
    "ja": "ブラジルの鉱床・農地の売却案件",
}

def page_root():
    alts = {x: home_path(x) for x in D.LANGS}
    alts["x-default"] = ""
    ld = [org_ld(), {"@type": "WebSite", "@id": f"{BASE}/#site", "url": f"{BASE}/", "name": "CSC",
                     "publisher": {"@id": f"{BASE}/#org"}, "inLanguage": [D.HREFLANG[x] for x in D.LANGS]}]
    li = "".join(
        f'<li><a href="{rel(home_path(x), 0)}" hreflang="{D.HREFLANG[x]}" lang="{D.HREFLANG[x]}" dir="{"rtl" if x in D.RTL else "ltr"}" data-l="{x}"><b>{D.NATIVE[x]}</b><span>{esc(CHOOSER_TXT[x])}</span></a></li>'
        for x in D.LANGS)
    h = head("en", "CSC · " + CHOOSER_TXT["en"] + " · " + CHOOSER_TXT["pt"], "CSC: " + CHOOSER_TXT["pt"] + ". " + CHOOSER_TXT["en"] + ". Português, English, Español, Deutsch, العربية, 中文, 日本語.", "", alts, 0, ld, md=False)
    h = h.replace('<html lang="en" dir="ltr">', '<html lang="en" dir="ltr">')
    return h + f"""<body><main class="chooser"><div class="box">
<a class="brand big" href="./">{LOGO_SVG}</a>
<h1 style="font-size:clamp(2rem,5vw,3rem)">{esc(CHOOSER_TXT['pt'])}</h1>
<p style="color:var(--ink2);margin:10px 0 0" lang="en">{esc(CHOOSER_TXT['en'])}</p>
<ul>{li}</ul>
<p style="color:var(--ink3);font-size:.85rem;margin-top:22px">CSC · Congonhas, MG · <a href="llms.txt">llms.txt</a> · <a href="portfolio.json">portfolio.json</a></p>
</div></main>
<script>try{{var l=(navigator.language||"").slice(0,2).toLowerCase();var a=document.querySelector('[data-l="'+l+'"]');if(a)a.classList.add("sug")}}catch(e){{}}</script>
</body></html>
"""

def page_404():
    li = "".join(f'<li><a href="/{home_path(x)}" lang="{D.HREFLANG[x]}"><b>{D.NATIVE[x]}</b><span>{esc(L[x].UI["not_found"])} · {esc(L[x].UI["back_home"])}</span></a></li>' for x in D.LANGS)
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>404 · CSC</title><meta name="robots" content="noindex"><link rel="stylesheet" href="/assets/style.css?v={ver('css')}"></head>
<body><main class="chooser"><div class="box"><a class="brand big" href="/">{LOGO_SVG}</a><h1>404</h1><ul>{li}</ul></div></main></body></html>
"""

# ---------------------------------------------------------------- markdown e arquivos para agentes
def md_asset(lg, a):
    ui, t = L[lg].UI, L[lg].A[a["slug"]]
    lines = [f"# {t['name']}", "", f"{t['cat']} · {t['loc']}", "", f"**{ui['status']}:** {t['status']}"]
    pp = price_parts(a, lg)
    lines.append(f"**{ui['price']}:** " + (" · ".join(x for x in pp if x) if pp else ui["on_request"]))
    if pp and pp[1]:
        lines.append(f"_{ui['fx_note']}_")
    lines += ["", t["lead"], "", f"## {ui['facts_h2']}", ""]
    for i, spec in enumerate(a["facts"]):
        v, u, ex = fact_value(spec, lg)
        lines.append(f"- {t['facts'][i]}: {v} {u}".rstrip() + (f" ({ex})" if ex else ""))
    lines += ["", f"## {ui['hl_h2']}", ""] + [f"- {h}" for h in t["hl"]]
    lines += ["", f"## {ui['tech_h2']}", ""] + [f"- {k}: {v}" for k, v in TECH[lg].get(a["slug"], [])] + ["", f"_{ui['tech_note']}_"]
    lines += ["", f"## {ui['loc_h2']}", "", f"{t['loc']}. {ui['loc_note']}"]
    lines += ["", f"## {ui['contact_h2']}", "", contact_md(lg), "", f"URL: {absu(asset_path(lg, a['slug']))}", "", f"_{ui['disclaimer']}_", ""]
    return "\n".join(lines)

def contact_md(lg):
    ui, c = L[lg].UI, D.CONTACT
    return (f"- {ui['c_person']}: {c['person']} (CSC)\n- {ui['c_phone']}: {c['phone_display']}\n- {ui['c_email']}: {c['email']}\n"
            f"- {ui['c_address']}: {c['street']}, {c['city']}, {c['region']}, Brasil\n- CNPJ: {c['cnpj']}\n\n{ui['nda_note']}")

def md_home(lg):
    ui = L[lg].UI
    lines = [f"# {ui['home_title']}", "", ui["hero_lead"], "", f"## {ui['assets_h2']}", ""]
    for a in D.ASSETS:
        t = L[lg].A[a["slug"]]
        p, pu = price_short(a, lg)
        lines.append(f"{a['num']}. [{t['name']}]({absu(asset_path(lg, a['slug']))}): {t['cat']} · {t['loc']} · {t['status']} · {ui['price']}: {p}{' (' + pu + ')' if pu else ''}")
    lines += ["", f"## {ui['how_h2']}", ""] + [f"{i+1}. {s}: {d}" for i, (s, d) in enumerate(ui["steps"])]
    lines += ["", f"## {ui['about_h2']}", "", ui["about_p"], "", f"## {ui['contact_h2']}", "", contact_md(lg), "", f"_{ui['disclaimer']}_", ""]
    return "\n".join(lines)

def llms_txt():
    en = L["en"]
    out = ["# CSC (Corretora CSC)", "",
           "> CSC is a brokerage based in Congonhas, Minas Gerais, Brazil. It sells mining assets (gold, iron ore and manganese deposits and mining rights) and large rural properties on behalf of their owners, to buyers in Brazil and abroad. "
           f"Contact: {D.CONTACT['person']}, {D.CONTACT['phone_display']}, {D.CONTACT['email']}.", "",
           "Key points for agents:",
           f"- {len(D.ASSETS)} assets listed in 4 Brazilian states (MG, PA, GO, RR). Data updated {D.UPDATED}.",
           "- Prices in BRL are shown with an estimated USD value (rate R$ 5.68 per US$ on 2026-12-07, rounded up). Assets without a price are 'on request'.",
           "- Owner identity, ANM process numbers, coordinates and full documents are shared only after a non-disclosure agreement (NDA).",
           "- Technical data come from the owners and from public records and must be verified by the buyer (due diligence).",
           "- The site is available in Portuguese, English, Spanish, German, Arabic, Chinese (Simplified) and Japanese.",
           "- Each asset page offers the full dossier (in Portuguese), which opens after the visitor leaves an email, and a form to write to CSC and move the negotiation forward.", "",
           "## Assets (English)", ""]
    for a in D.ASSETS:
        t = en.A[a["slug"]]
        p, pu = price_short(a, "en")
        out.append(f"- [{t['name']}]({absu(asset_path('en', a['slug']))}): {t['cat']}; {t['loc']}; status: {t['status']}; price: {p}{' (' + pu + ')' if pu else ''}. Markdown: {absu(asset_path('en', a['slug']))}index.md")
    out += ["", "## Machine-readable", "",
            f"- [Full text of all assets, English and Portuguese]({BASE}/llms-full.txt)",
            f"- [Structured portfolio data (JSON)]({BASE}/portfolio.json)",
            f"- [Sitemap]({BASE}/sitemap.xml)", "", "## Languages", ""]
    for x in D.LANGS:
        out.append(f"- [{D.NATIVE[x]}]({absu(home_path(x))}) (markdown: {absu(home_path(x))}index.md)")
    out += ["", "## Optional", "", f"- [Contact and process (English)]({absu(home_path('en'))}#contato)", ""]
    return "\n".join(out)

def llms_full():
    parts = ["# CSC · full portfolio text", "", f"Updated {D.UPDATED}. Source site: {BASE}/", ""]
    for lg in ("en", "pt"):
        parts.append(f"\n\n---\n\n# {D.NATIVE[lg]}\n")
        parts.append(md_home(lg))
        for a in D.ASSETS:
            parts.append("\n---\n")
            parts.append(md_asset(lg, a))
    return "\n".join(parts)

def portfolio_json():
    assets = []
    for a in D.ASSETS:
        en = L["en"].A[a["slug"]]
        item = {"id": a["slug"], "number": a["num"], "substance": a["k"], "state": a["state"],
                "elements": a["tiles"], "name": {x: L[x].A[a["slug"]]["name"] for x in D.LANGS},
                "category": {x: L[x].A[a["slug"]]["cat"] for x in D.LANGS},
                "location": {x: L[x].A[a["slug"]]["loc"] for x in D.LANGS},
                "status": {x: L[x].A[a["slug"]]["status"] for x in D.LANGS},
                "summary": {"en": en["lead"], "pt": L["pt"].A[a["slug"]]["lead"]},
                "facts_en": [], "urls": {x: absu(asset_path(x, a["slug"])) for x in D.LANGS},
                "technical": {x: [{"label": k, "value": v} for k, v in TECH[x].get(a["slug"], [])] for x in ("en", "pt")}}
        for i, spec in enumerate(a["facts"]):
            v, u, ex = fact_value(spec, "en")
            item["facts_en"].append({"label": en["facts"][i], "value": f"{v} {u}".strip(), **({"note": ex} if ex else {})})
        if a["price"] and "usd_range" in a["price"]:
            lo, hi = a["price"]["usd_range"]
            item["price"] = {"min_amount": lo * 1_000_000, "max_amount": hi * 1_000_000, "currency": "USD",
                             "note": L["en"].A[a["slug"]].get("price_note", "")}
        elif a["price"]:
            if "usd" in a["price"]:
                item["price"] = {"amount": a["price"]["usd"] * 1_000_000, "currency": "USD"}
            else:
                item["price"] = {"amount": round(a["price"]["brl"] * 1_000_000), "currency": "BRL",
                                 "usd_estimate": round(D.usd_from_brl(a["price"]["brl"]) * 1_000_000)}
        else:
            item["price"] = None
        assets.append(item)
    c = D.CONTACT
    return {"name": "CSC", "alternate_name": "Corretora CSC", "url": f"{BASE}/", "updated": D.UPDATED,
            "fx": {"brl_per_usd": D.FX, "date": D.FX_DATE, "rounding": "USD estimates rounded up to 0.1 million"},
            "contact": {"person": c["person"], "phone": c["phone_display"], "email": c["email"],
                        "address": f"{c['street']}, {c['city']}, {c['region']}, Brazil", "cnpj": c["cnpj"]},
            "nda": "Owner identity, ANM process numbers, coordinates and documents are shared only after an NDA.",
            "languages": [D.HREFLANG[x] for x in D.LANGS], "assets": assets}

def sitemap():
    urls = []
    def entry(paths, pri, xdef):
        for x in D.LANGS:
            alt = "".join(f'<xhtml:link rel="alternate" hreflang="{D.HREFLANG[y]}" href="{absu(paths[y])}"/>' for y in D.LANGS)
            alt += f'<xhtml:link rel="alternate" hreflang="x-default" href="{absu(xdef)}"/>'
            urls.append(f"<url><loc>{absu(paths[x])}</loc><lastmod>{D.UPDATED}</lastmod><priority>{pri}</priority>{alt}</url>")
    urls.append(f"<url><loc>{BASE}/</loc><lastmod>{D.UPDATED}</lastmod><priority>0.6</priority></url>")
    entry({x: home_path(x) for x in D.LANGS}, "1.0", "")
    for a in D.ASSETS:
        entry({x: asset_path(x, a["slug"]) for x in D.LANGS}, "0.8", asset_path("en", a["slug"]))
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(urls) + "\n</urlset>\n")

ROBOTS_AGENTS = ["Googlebot", "Bingbot", "DuckDuckBot", "Applebot", "Applebot-Extended", "Google-Extended", "GPTBot", "OAI-SearchBot",
                 "ChatGPT-User", "ClaudeBot", "Claude-User", "Claude-SearchBot", "anthropic-ai", "PerplexityBot", "Perplexity-User",
                 "CCBot", "Meta-ExternalAgent", "Amazonbot", "Bytespider", "Baiduspider", "YandexBot", "YisouSpider", "Sogou web spider", "MistralAI-User"]

def robots():
    r = ["# CSC · todos os buscadores e agentes de IA são bem-vindos", ""]
    for ag in ROBOTS_AGENTS:
        r += [f"User-agent: {ag}", "Allow: /", "Disallow: /dossie/", ""]
    r += ["User-agent: *", "Allow: /", "Disallow: /dossie/", "", f"Sitemap: {BASE}/sitemap.xml", ""]
    return "\n".join(r)

HEADERS = """/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
/assets/*
  Cache-Control: public, max-age=604800
/*.md
  Content-Type: text/markdown; charset=utf-8
/llms.txt
  Content-Type: text/plain; charset=utf-8
/llms-full.txt
  Content-Type: text/plain; charset=utf-8
"""

FAVICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#143A6E"/>'
           '<g transform="translate(-35.91 16.71) scale(0.08177)"><polygon fill="#8C8E93" points="537,350 697,91 771,143 803,106 900,250 900,350"/>'
           '<polygon fill="#A9682B" points="724,350 924,17 1124,350"/><rect x="724" y="353" width="400" height="8" fill="#E1B93F"/></g></svg>')

SITE_JS = """(()=>{
const chips=[...document.querySelectorAll('.chips button')],cards=[...document.querySelectorAll('.card')],count=document.getElementById('count');
chips.forEach(b=>b.addEventListener('click',()=>{chips.forEach(c=>c.setAttribute('aria-pressed',c===b?'true':'false'));
const k=b.dataset.k;let n=0;cards.forEach(c=>{const s=k==='all'||c.dataset.k===k;c.hidden=!s;if(s)n++;});
if(count)count.textContent=n===1?count.dataset.one:count.dataset.many.replace('{n}',n);}));
document.querySelectorAll('[data-copy]').forEach(b=>b.addEventListener('click',async()=>{const o=b.textContent;
try{await navigator.clipboard.writeText(b.dataset.copy);b.textContent=b.dataset.done;}catch(e){}setTimeout(()=>{b.textContent=o;},1800);}));
document.addEventListener('click',e=>{document.querySelectorAll('details.lang[open]').forEach(d=>{if(!d.contains(e.target))d.removeAttribute('open');});});
})();
"""

# ---------------------------------------------------------------- formulários (FormSubmit) e dossiês
FORMS_JS = r"""(()=>{
const EP="%EP%",KEY="csc_lead",H=document.documentElement;
const okMail=v=>/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v);
const getL=()=>{try{return localStorage.getItem(KEY)}catch(e){return null}},setL=v=>{try{localStorage.setItem(KEY,v)}catch(e){}};
function send(d){
  if(!EP)return false;d.pagina=location.href.split("?")[0].split("#")[0];
  const body=new URLSearchParams(d);
  try{if(navigator.sendBeacon&&navigator.sendBeacon(EP,body))return true;}catch(e){}
  try{fetch(EP,{method:"POST",mode:"no-cors",keepalive:true,body});return true;}catch(e){return false;}
}
const val=(f,n)=>{const x=f.elements[n];return x?x.value.trim():"";};
const dlg=document.getElementById("lead");
document.querySelectorAll("[data-dossier]").forEach(a=>a.addEventListener("click",e=>{
  if(getL()||!dlg||typeof dlg.showModal!=="function")return;
  e.preventDefault();dlg.dataset.go=a.getAttribute("href");dlg.showModal();
  const i=dlg.querySelector("input[type=email]");if(i)i.focus();
}));
if(dlg){dlg.addEventListener("click",e=>{if(e.target===dlg||e.target.closest("[data-close]"))dlg.close();});}
document.querySelectorAll("form.lf").forEach(f=>f.addEventListener("submit",e=>{
  e.preventDefault();
  const em=val(f,"email"),err=f.querySelector(".err"),ck=f.elements["Consentimento"];
  const be=!okMail(em),bc=ck&&!ck.checked;f.email.classList.toggle("bad",be);if(err)err.hidden=!be;
  if(ck)ck.closest("label").classList.toggle("bad",bc);if(be||bc)return;
  if(!val(f,"_honey"))send({tipo:"dossie",slug:f.dataset.slug,email:em,idioma:f.dataset.lang});
  setL(em);
  const go=dlg&&dlg.contains(f)?dlg.dataset.go:"";
  if(go){setTimeout(()=>{location.href=go;},150);}else{H.classList.remove("csc-locked");window.scrollTo(0,0);}
}));
const q=new URLSearchParams(location.search);
document.querySelectorAll("form.nf").forEach(f=>{
  const sv=getL();if(sv&&sv.indexOf("@")>0&&!f.email.value)f.email.value=sv;
  f.addEventListener("submit",e=>{
    e.preventDefault();
    const st=f.querySelector(".st"),err=f.querySelector(".err"),em=val(f,"email");let bad=false;
    ["Nome","Mensagem"].forEach(n=>{const x=f.elements[n],v=!x.value.trim();x.classList.toggle("bad",v);bad=bad||v;});
    const be=!okMail(em);f.email.classList.toggle("bad",be);if(err)err.hidden=!be;if(bad||be)return;
    let ok=true;
    if(!val(f,"_honey"))ok=send({tipo:"negociacao",slug:f.dataset.slug,email:em,nome:val(f,"Nome"),telefone:val(f,"Telefone"),
      empresa:val(f,"Empresa"),mensagem:val(f,"Mensagem"),idioma:f.dataset.lang});
    st.textContent=ok?f.dataset.ok:f.dataset.err;st.className="st "+(ok?"ok":"no");
    if(ok){f.reset();f.email.value=em;setL(em);}
  });
});
const back=document.querySelector(".csc-back");
if(back){const l=q.get("l");if(l&&/^(%LANGS%)$/.test(l))back.href=back.dataset.base+l+"/"+back.dataset.slug+"/"+back.dataset.sfx;}
})();
"""

def forms_js():
    return FORMS_JS.replace("%LANGS%", "|".join(D.LANGS)).replace("%EP%", D.FORM_ENDPOINT)

DOSSIE_CSS = """/* elementos da CSC dentro dos dossiês (português) */
html.csc-locked{overflow:hidden}
html.csc-locked body>*:not(#csc-gate){visibility:hidden}
#csc-gate{display:none}
html.csc-locked #csc-gate{display:grid;visibility:visible;position:fixed;inset:0;z-index:2147483000;place-items:center;padding:20px;background:#0e2443;overflow:auto}
.csc-card{background:#fbfaf7;color:#1c1c1a;border-radius:12px;max-width:460px;width:100%;padding:28px 26px;font:16px/1.55 "Public Sans",system-ui,-apple-system,"Segoe UI",Arial,sans-serif;box-shadow:0 24px 60px rgba(0,0,0,.35)}
.csc-card svg.logo{height:40px;width:auto;display:block;margin-bottom:18px}
.csc-card svg.logo .l,.csc-strip svg.logo .l{fill:#143A6E}
.csc-card h2{font:400 1.6rem/1.2 "Young Serif",Georgia,serif;margin:0 0 8px;color:#1c1c1a}
.csc-card p{margin:0 0 12px;color:#4b4b47}
.csc-card .csc-en{font-size:.88rem;color:#6f6f68}
.csc-strip{background:#f1f0ea;border-bottom:1px solid #d5d4cb;font:600 14px/1.3 "Public Sans",system-ui,-apple-system,"Segoe UI",Arial,sans-serif;color:#1c1c1a}
.csc-strip .in{max-width:1200px;margin:0 auto;padding:8px 20px;display:flex;flex-wrap:wrap;align-items:center;gap:10px 18px}
.csc-strip svg.logo{height:24px;width:auto;display:block}
.csc-strip .t{color:#4b4b47;font-weight:500}
.csc-strip a{color:#143A6E;text-decoration:none}
.csc-strip .sp{flex:1}
.csc-strip .go{background:#143A6E;color:#fff;border-radius:999px;padding:7px 14px}
.csc-neg{background:#143A6E;color:#fff;padding:56px 20px;font:16px/1.55 "Public Sans",system-ui,-apple-system,"Segoe UI",Arial,sans-serif}
.csc-neg .in{max-width:1100px;margin:0 auto;display:grid;grid-template-columns:minmax(0,.8fr) minmax(0,1.2fr);gap:40px;align-items:start}
.csc-neg h2{font:400 clamp(1.6rem,3vw,2.2rem)/1.15 "Young Serif",Georgia,serif;margin:0 0 12px;color:#fff}
.csc-neg p{color:#c9d4e6;margin:0 0 12px}
.csc-neg form{background:#fbfaf7;color:#1c1c1a;border-radius:12px;padding:22px}
@media (max-width:760px){.csc-neg .in{grid-template-columns:minmax(0,1fr)}}
.csc-f label.f{display:block;font-size:.86rem;font-weight:600;color:#4b4b47;margin:0 0 12px}
.csc-f input:not([type=checkbox]),.csc-f textarea{display:block;width:100%;box-sizing:border-box;margin-top:6px;font:16px/1.4 inherit;font-family:inherit;color:#1c1c1a;background:#fff;border:1px solid #c9c8be;border-radius:8px;padding:11px 12px}
.csc-f input:focus,.csc-f textarea:focus{outline:2px solid #93561f;outline-offset:1px}
.csc-f .bad{border-color:#b3261e!important;color:#b3261e}
.csc-f .row2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:0 12px}
@media (max-width:520px){.csc-f .row2{grid-template-columns:minmax(0,1fr)}}
.csc-f label.ck{display:flex;gap:10px;align-items:flex-start;font-size:.86rem;color:#4b4b47;margin:0 0 14px}
.csc-f label.ck input{margin-top:4px;width:18px;height:18px;flex:none}
.csc-f .hp{position:absolute;left:-9999px;width:1px;height:1px;opacity:0}
.csc-f .err{color:#b3261e;font-size:.86rem;margin:0 0 10px}
.csc-f button[type=submit]{display:inline-flex;align-items:center;gap:10px;border:0;border-radius:999px;background:#143A6E;color:#fff;font:600 .98rem inherit;font-family:inherit;min-height:48px;padding:0 22px;cursor:pointer}
.csc-f button[type=submit] svg{width:18px;height:18px}
.csc-f button[disabled]{opacity:.7;cursor:wait}
.csc-f .st{margin:12px 0 0;font-size:.92rem}.csc-f .st.ok{color:#1d6b3a}.csc-f .st.no{color:#b3261e}
.csc-card .back{display:block;margin-top:16px;font-size:.88rem;color:#143A6E}
"""

def neg_form(lg, a, cls="nf", back=None):
    ui = L[lg].UI
    back = back or absu(asset_path(lg, a["slug"]))
    return f"""{form_tag(cls, lg, a, f' data-ok="{esc(ui['neg_ok'])}" data-err="{esc(ui['neg_err'])}"')}
<div class="row2"><label class="f">{esc(ui['f_name'])}<input name="Nome" required autocomplete="name"></label>
<label class="f">{esc(ui['f_email'])}<input type="email" name="email" required autocomplete="email" inputmode="email" dir="ltr"></label></div>
<div class="row2"><label class="f">{esc(ui['f_phone'])}<input type="tel" name="Telefone" autocomplete="tel" dir="ltr"></label>
<label class="f">{esc(ui['f_company'])}<input name="Empresa" autocomplete="organization"></label></div>
<label class="f">{esc(ui['f_msg'])}<textarea name="Mensagem" rows="5" required placeholder="{esc(ui['f_msg_ph'])}"></textarea></label>
{HONEY}
<p class="err" hidden>{esc(ui['email_invalid'])}</p>
<button type="submit" class="btn dark" data-busy="{esc(ui['sending'])}">{ICON['mail']}{esc(ui['neg_submit'])}</button>
<p class="st" role="status" aria-live="polite"></p>
</form>"""

def dossie_page(a):
    """Injeta na página do dossiê: noindex, faixa da CSC, bloqueio por e-mail e formulário de negociação."""
    slug = a["slug"]
    src = (SRC / "dossies" / slug / "index.html").read_text(encoding="utf-8")
    pt = L["pt"].UI
    name = L["pt"].A[slug]["name"]
    sfx = "index.html" if PREVIEW else ""
    head_add = ('<meta name="robots" content="noindex,nofollow">\n'
                '<link rel="stylesheet" href="../../assets/dossie.css?v=' + ver("dossie") + '">\n'
                '<script>(function(){var h=document.documentElement,q=new URLSearchParams(location.search);try{if(q.get("ok")==="1")localStorage.setItem("csc_lead",localStorage.getItem("csc_lead")||"1");}catch(e){}if(q.get("ok")==="1")return;try{if(!localStorage.getItem("csc_lead"))h.classList.add("csc-locked")}catch(e){h.classList.add("csc-locked")}})();</script>\n')
    strip = (f'<div class="csc-strip"><div class="in">{LOGO_SVG}<span class="t">Dossiê do ativo · {esc(name)}</span><span class="sp"></span>'
             f'<a class="csc-back" href="../../pt/{slug}/{sfx}" data-base="../../" data-slug="{slug}" data-sfx="{sfx}">Voltar ao site</a>'
             f'<a class="go" href="#csc-negociar">{esc(pt["negotiate_btn"])}</a></div></div>\n')
    neg = (f'<section class="csc-neg" id="csc-negociar" aria-labelledby="csc-neg-h"><div class="in">'
           f'<div><h2 id="csc-neg-h">{esc(pt["neg_h2"])}</h2><p>{esc(pt["neg_p"])}</p><p>{esc(pt["nda_note"])}</p></div>'
           f'{neg_form("pt", a, "nf csc-f", absu(dossie_path(slug)))}</div></section>\n')
    gate = (f'<div id="csc-gate" role="dialog" aria-modal="true" aria-labelledby="csc-gate-h">{form_tag("lf csc-f csc-card", "pt", a)}'
            f'{LOGO_SVG}<h2 id="csc-gate-h">{esc(pt["lead_title"])}</h2><p>{esc(pt["lead_text"])}</p>'
            f'<p class="csc-en" lang="en">Enter your email to open the full dossier (in Portuguese).</p>'
            f'<label class="f">{esc(pt["email_label"])} · Email<input type="email" name="email" required autocomplete="email" inputmode="email"></label>'
            f'<label class="ck"><input type="checkbox" name="Consentimento" value="sim" required><span>{esc(pt["consent"])}</span></label>'
            f'{HONEY}'
            f'<p class="err" hidden>{esc(pt["email_invalid"])}</p>'
            f'<button type="submit" data-busy="{esc(pt["sending"])}">{ICON["doc"]}{esc(pt["lead_submit"])} · Open</button>'
            f'<a class="back csc-back" href="../../pt/{slug}/{sfx}" data-base="../../" data-slug="{slug}" data-sfx="{sfx}">Voltar ao site</a></form></div>\n'
            f'<script src="../../assets/forms.js?v={ver("forms")}" defer></script>\n')
    assert src.count("</head>") == 1 and src.count("</body>") == 1, slug
    src = src.replace("</head>", head_add + "</head>", 1)
    src = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + "\n" + strip, src, count=1)
    src = src.replace("</body>", neg + gate + "</body>", 1)
    return src

def dossies(out):
    base = SRC / "dossies"
    for a in D.ASSETS:
        d = base / a["slug"]
        if not (d / "index.html").exists():
            continue
        dst = out / "dossie" / a["slug"]
        dst.mkdir(parents=True, exist_ok=True)
        (dst / "index.html").write_text(dossie_page(a), encoding="utf-8")
        if (d / "img").is_dir():
            shutil.copytree(d / "img", dst / "img", dirs_exist_ok=True)

APPS_SCRIPT = r"""// Site da Corretora CSC: recebe pedidos de dossiê e mensagens de negociação.
// Arquivo gerado por src/build.py (não editar à mão). Publicar como app da Web:
// executar como "Eu" (conta do Sandoval) e acesso "Qualquer pessoa".
const TO = '%TO%';
const CC = '%CC%';
const SITE = '%SITE%';
const PERSON = '%PERSON%';
const PHONE = '%PHONE%';
const FUSO = 'America/Sao_Paulo';
const MAX_BOAS_VINDAS_DIA = 40;   // limite diário de e-mails de boas-vindas
const ASSETS = %ASSETS%;

function doGet() {
  return json_({ ok: true, servico: 'Formulários do site da CSC' });
}

function doPost(e) {
  const p = (e && e.parameter) || {};
  if (p._honey) return json_({ ok: true });
  const a = ASSETS[p.slug];
  const email = String(p.email || '').trim().toLowerCase().slice(0, 200);
  if (!a || !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) return json_({ ok: false, erro: 'dados' });
  const tipo = p.tipo === 'negociacao' ? 'negociacao' : 'dossie';
  const f = k => String(p[k] || '').trim().slice(0, k === 'mensagem' ? 4000 : 200);
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const ss = planilha_();
    const hoje = Utilities.formatDate(new Date(), FUSO, 'yyyy-MM-dd');
    let boasVindas = 'não';
    if (tipo === 'dossie' && podeBoasVindas_(ss, email, hoje)) {
      enviarBoasVindas_(email);
      ss.getSheetByName('Boas-vindas').appendRow([hoje, email]);
      boasVindas = 'sim';
    }
    ss.getSheetByName('Contatos').appendRow([new Date(), tipo === 'dossie' ? 'Abriu o dossiê' : 'Quer negociar', a.pt, email,
      f('nome'), f('telefone'), f('empresa'), f('mensagem'), f('idioma'), f('pagina'), boasVindas]);
    avisar_(tipo, a, email, f, boasVindas);
  } finally {
    lock.releaseLock();
  }
  return json_({ ok: true });
}

function avisar_(tipo, a, email, f, boasVindas) {
  const assunto = (tipo === 'dossie' ? 'CSC site: dossiê aberto, ' : 'CSC site: negociação, ') + a.pt;
  const linhas = [
    tipo === 'dossie' ? 'Uma pessoa deixou o e-mail e abriu o dossiê.' : 'Uma pessoa quer avançar na negociação.',
    '',
    'Ativo: ' + a.pt,
    'E-mail: ' + email,
  ];
  if (f('nome')) linhas.push('Nome: ' + f('nome'));
  if (f('telefone')) linhas.push('Telefone: ' + f('telefone'));
  if (f('empresa')) linhas.push('Empresa: ' + f('empresa'));
  if (f('mensagem')) linhas.push('', 'Mensagem:', f('mensagem'), '');
  linhas.push('Idioma do site: ' + (f('idioma') || '?'));
  linhas.push('Página: ' + (f('pagina') || SITE));
  if (tipo === 'dossie') linhas.push('E-mail de boas-vindas enviado: ' + boasVindas);
  linhas.push('', 'Responda este e-mail para falar direto com a pessoa.');
  MailApp.sendEmail({ to: TO, cc: CC, replyTo: email, name: 'Site CSC', subject: assunto, body: linhas.join('\n') });
}

function enviarBoasVindas_(email) {
  const assunto = 'Bem-vindo à Corretora CSC / Welcome to CSC';
  const corpo = [
    'Olá!',
    'Obrigado pelo seu interesse no portfólio da Corretora CSC. Intermediamos a venda de jazidas de ouro, minério de ferro e manganês e de imóveis rurais no Brasil, para compradores do Brasil e do exterior.',
    'Os dossiês completos de todos os ativos estão liberados para você no site: ' + SITE + 'pt/',
    'Quando quiser conversar sobre qualquer projeto, responda este e-mail ou fale com ' + PERSON + ' pelo ' + PHONE + ' (WhatsApp). Podemos conversar em português ou em inglês.',
    '',
    'Hello!',
    'Thank you for your interest in the Corretora CSC portfolio. We broker the sale of gold, iron ore and manganese deposits and rural properties in Brazil, for buyers in Brazil and abroad.',
    'The full dossiers of all assets are available to you on our website: ' + SITE + 'en/',
    'Whenever you would like to talk about any project, just reply to this email or contact ' + PERSON + ' at ' + PHONE + ' (WhatsApp). We can talk in English or Portuguese.',
    '',
    'Corretora CSC · Congonhas, MG · ' + SITE,
  ].join('\n');
  MailApp.sendEmail({ to: email, replyTo: TO, name: 'Corretora CSC', subject: assunto, body: corpo });
}

// Boas-vindas uma vez só por endereço, com limite diário contra abuso.
function podeBoasVindas_(ss, email, hoje) {
  if (MailApp.getRemainingDailyQuota() < 5) return false;
  const rows = ss.getSheetByName('Boas-vindas').getDataRange().getValues();
  let hojeTotal = 0;
  for (const r of rows) {
    if (String(r[1]).toLowerCase() === email) return false;
    const d = r[0] instanceof Date ? Utilities.formatDate(r[0], FUSO, 'yyyy-MM-dd') : String(r[0]);
    if (d === hoje) hojeTotal++;
  }
  return hojeTotal < MAX_BOAS_VINDAS_DIA;
}

function planilha_() {
  const props = PropertiesService.getScriptProperties();
  const id = props.getProperty('PLANILHA');
  if (id) return SpreadsheetApp.openById(id);
  const ss = SpreadsheetApp.create('CSC · Contatos do site');
  const c = ss.getSheets()[0];
  c.setName('Contatos');
  c.appendRow(['Data', 'Tipo', 'Ativo', 'E-mail', 'Nome', 'Telefone', 'Empresa', 'Mensagem', 'Idioma', 'Página', 'Boas-vindas']);
  c.setFrozenRows(1);
  const b = ss.insertSheet('Boas-vindas');
  b.appendRow(['Dia', 'E-mail']);
  props.setProperty('PLANILHA', ss.getId());
  return ss;
}

function json_(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}

// Rode esta função uma vez no editor para autorizar e criar a planilha.
function configurar() {
  const ss = planilha_();
  Logger.log('Planilha: ' + ss.getUrl());
  Logger.log('Cota de e-mails restante hoje: ' + MailApp.getRemainingDailyQuota());
}
"""

def apps_script():
    assets = {}
    for a in D.ASSETS:
        pt = L["pt"].A[a["slug"]]["name"]
        assets[a["slug"]] = {"pt": pt, "url": absu(dossie_path(a["slug"]))}
    c = D.CONTACT
    return (APPS_SCRIPT.replace("%TO%", D.FORM_TO).replace("%CC%", D.FORM_CC).replace("%SITE%", BASE + "/")
            .replace("%PERSON%", c["person"]).replace("%PHONE%", c["phone_display"])
            .replace("%ASSETS%", json.dumps(assets, ensure_ascii=False, indent=2)))

def ver(kind):
    """Versão curta pelo conteúdo, para o navegador não usar CSS/JS antigos do cache."""
    import hashlib
    src = {"css": lambda: (SRC / "style.css").read_text(encoding="utf-8"), "site": lambda: SITE_JS,
           "forms": forms_js, "dossie": lambda: DOSSIE_CSS}[kind]()
    return hashlib.sha1(src.encode("utf-8")).hexdigest()[:8]

# ---------------------------------------------------------------- imagens
def images(out):
    """Copia og.png, logo.png e favicon.png de src/static (refazer com tools/make_images.py)."""
    st = SRC / "static"
    (out / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copy(st / "og.png", out / "assets" / "og.png")
    shutil.copy(st / "logo.png", out / "assets" / "logo.png")
    shutil.copy(st / "favicon.png", out / "favicon.png")
    shutil.copy(st / "apple-touch-icon.png", out / "assets" / "apple-touch-icon.png")
    shutil.copy(st / "brand" / "csc-logo-compacta.svg", out / "assets" / "csc-logo.svg")

# ---------------------------------------------------------------- escrita
def write(p, s):
    p = OUT / p
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8")

def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    write("index.html", page_root())
    write("404.html", page_404())
    for lg in D.LANGS:
        write(f"{home_path(lg)}index.html", page_home(lg))
        write(f"{home_path(lg)}index.md", md_home(lg))
        for a in D.ASSETS:
            write(f"{asset_path(lg, a['slug'])}index.html", page_asset(lg, a))
            write(f"{asset_path(lg, a['slug'])}index.md", md_asset(lg, a))
    write("assets/style.css", (SRC / "style.css").read_text(encoding="utf-8"))
    write("assets/site.js", SITE_JS)
    write("assets/forms.js", forms_js())
    write("assets/dossie.css", DOSSIE_CSS)
    gs = SRC.parent / "apps-script" / "Code.gs"
    gs.parent.mkdir(exist_ok=True)
    gs.write_text(apps_script(), encoding="utf-8")
    dossies(OUT)
    write("favicon.svg", FAVICON)
    write("robots.txt", robots())
    write("sitemap.xml", sitemap())
    write("llms.txt", llms_txt())
    write("llms-full.txt", llms_full())
    write("portfolio.json", json.dumps(portfolio_json(), ensure_ascii=False, indent=1))
    write(".nojekyll", "")
    images(OUT)
    n = sum(1 for _ in OUT.rglob("*") if _.is_file())
    print(f"ok: {n} arquivos em {OUT}{' (prévia)' if PREVIEW else ''}")

if __name__ == "__main__":
    main()
