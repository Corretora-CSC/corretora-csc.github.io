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
    dr.polygon([(80, 120), (96, 104), (112, 120), (96, 136)], fill="#8c5c06")
    dr.text((128, 88), "CSC", font=font("DejaVuSerif.ttf", 72), fill="#1c1c1a")
    dr.text((80, 200), "Jazidas minerais e imóveis", font=font("DejaVuSerif.ttf", 40), fill="#1c1c1a")
    dr.text((80, 250), "rurais à venda no Brasil", font=font("DejaVuSerif.ttf", 40), fill="#1c1c1a")
    dr.text((80, 330), "Mining assets and rural land for sale in Brazil", font=font("DejaVuSans.ttf", 24), fill="#4b4b47")
    dr.text((80, 366), "Ouro · Ferro · Manganês · Fazenda", font=font("DejaVuSans.ttf", 24), fill="#4b4b47")
    dr.line([(80, 450), (560, 450)], fill="#d5d4cb", width=2)
    dr.text((80, 470), "PT · EN · ES · AR · ZH · JA", font=font("DejaVuSans-Bold.ttf", 22), fill="#8c5c06")
    dr.text((80, 510), D.BASE_URL.replace("https://", "").rstrip("/"), font=font("DejaVuSans.ttf", 22), fill="#6f6f68")
    im.save(st / "og.png")
    for size, name in ((512, "logo.png"), (64, "favicon.png")):
        lg = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d2 = ImageDraw.Draw(lg)
        d2.rounded_rectangle([0, 0, size - 1, size - 1], radius=int(size * .22), fill="#1c1c1a")
        c, r = size / 2, size * .24
        d2.polygon([(c, c - r), (c + r, c), (c, c + r), (c - r, c)], fill="#e3b04b")
        lg.save(st / name)
    print("ok:", st)


if __name__ == "__main__":
    main()
