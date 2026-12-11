#!/usr/bin/env python3
"""Refaz src/static/og.png (imagem de compartilhamento), logo.png e favicon.png.
Rodar de novo se mudar o endereço do site (BASE_URL), as cores ou os ativos do mapa.
Requer: pip install pillow "geopandas==0.14.4" e as fontes DejaVu."""
import sys, warnings
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SRC))
import data as D
from PIL import Image, ImageDraw, ImageFont

warnings.filterwarnings("ignore")
LON0, LAT0, SX, SY = -75.0, 6.5, 9.0, 9.4
FONTS = "/usr/share/fonts/truetype/dejavu/"


def font(name, size):
    try:
        return ImageFont.truetype(FONTS + name, size)
    except Exception:
        return ImageFont.load_default()


def proj(x, y):
    return (x - LON0) * SX, (LAT0 - y) * SY


def main():
    import geopandas as gpd
    st = SRC / "static"
    st.mkdir(exist_ok=True)
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), "#f1f0ea")
    dr = ImageDraw.Draw(im)
    wd = gpd.read_file(gpd.datasets.get_path("naturalearth_lowres"))
    s, ox, oy = 1.45, 650, 40

    def P(x, y):
        px, py = proj(x, y)
        return ox + px * s, oy + py * s

    for _, r in wd.iterrows():
        g = r.geometry
        for p in ([g] if g.geom_type == "Polygon" else list(g.geoms)):
            pts = [P(x, y) for x, y in p.exterior.coords]
            if r["name"] == "Brazil":
                dr.polygon(pts, fill="#fbfaf7", outline="#8d8c84")
            else:
                dr.polygon(pts, fill="#e3e2da", outline="#cfcec5")
    col = {"au": "#9a6a06", "fe": "#8a3a22", "mn": "#5f4a86", "ru": "#4a6838"}
    for a in D.ASSETS:
        x, y = P(a["lon"], a["lat"])
        dr.ellipse([x - 9, y - 9, x + 9, y + 9], fill=col[a["k"]], outline="#fbfaf7", width=3)
    dr.rectangle([0, 0, 620, H], fill="#f1f0ea")
    logo = Image.open(st / "brand" / "csc-logo-compacta.png").convert("RGBA")
    lw = 330
    logo = logo.resize((lw, round(logo.height * lw / logo.width)), Image.LANCZOS)
    im.paste(logo, (80, 70), logo)
    dr.text((80, 210), "Jazidas minerais e imóveis", font=font("DejaVuSerif.ttf", 40), fill="#143A6E")
    dr.text((80, 260), "rurais à venda no Brasil", font=font("DejaVuSerif.ttf", 40), fill="#143A6E")
    dr.text((80, 340), "Mining assets and rural land for sale in Brazil", font=font("DejaVuSans.ttf", 24), fill="#4b4b47")
    dr.text((80, 376), "Ouro · Ferro · Manganês · Fazenda", font=font("DejaVuSans.ttf", 24), fill="#4b4b47")
    dr.line([(80, 450), (560, 450)], fill="#d5d4cb", width=2)
    dr.text((80, 470), "PT · EN · ES · AR · ZH · JA", font=font("DejaVuSans-Bold.ttf", 22), fill="#93561f")
    dr.text((80, 510), D.BASE_URL.replace("https://", "").rstrip("/"), font=font("DejaVuSans.ttf", 22), fill="#6f6f68")
    im.save(st / "og.png")

    # logo quadrada em fundo branco (dados estruturados do Google)
    sq = Image.new("RGB", (600, 600), "white")
    lg = Image.open(st / "brand" / "csc-logo-compacta.png").convert("RGBA")
    lw = 520
    lg = lg.resize((lw, round(lg.height * lw / lg.width)), Image.LANCZOS)
    sq.paste(lg, ((600 - lw) // 2, (600 - lg.height) // 2), lg)
    sq.save(st / "logo.png")

    # ícones: montanhas da marca sobre o azul-marinho (desenhados em 8x e reduzidos)
    def icon(size, radius):
        k = 8
        S = size * k
        ic = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(ic)
        d.rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * radius), fill="#143A6E")
        sc = S * 0.75 / 587
        ox = (S - 587 * sc) / 2 - 537 * sc
        oy = (S - 345 * sc) / 2 - 17 * sc
        T = lambda pts: [(ox + x * sc, oy + y * sc) for x, y in pts]
        d.polygon(T([(537, 350), (697, 91), (771, 143), (803, 106), (900, 250), (900, 350)]), fill="#8C8E93")
        d.polygon(T([(724, 350), (924, 17), (1124, 350)]), fill="#A9682B")
        d.rectangle(T([(724, 353), (1124, 362)]), fill="#E1B93F")
        return ic.resize((size, size), Image.LANCZOS)
    icon(64, .22).save(st / "favicon.png")
    icon(180, 0).convert("RGB").save(st / "apple-touch-icon.png")
    print("ok:", st)


if __name__ == "__main__":
    main()
