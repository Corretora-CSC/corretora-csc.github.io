#!/usr/bin/env python3
"""Gera src/map_geo.json (contornos do Brasil e vizinhos para o mapa do site).
Só precisa rodar de novo se mudar a projeção ou o recorte do mapa.
Requer: pip install "geopandas==0.14.4" (versão que ainda traz o naturalearth_lowres)."""
import json, warnings
from pathlib import Path

warnings.filterwarnings("ignore")
import geopandas as gpd
from shapely.geometry import box

LON0, LAT0, SX, SY = -75.0, 6.5, 9.0, 9.4


def proj(x, y):
    return (x - LON0) * SX, (LAT0 - y) * SY


def path(geom):
    polys = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
    d = []
    for p in polys:
        pts = [proj(x, y) for x, y in p.exterior.coords]
        d.append("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z")
    return "".join(d)


def main():
    W = gpd.read_file(gpd.datasets.get_path("naturalearth_lowres"))
    clip = box(-80, -40, -28, 13)
    nb, br = [], ""
    for _, r in W.iterrows():
        g = r.geometry.intersection(clip)
        if g.is_empty:
            continue
        g = g.simplify(0.03)
        if g.is_empty or g.geom_type not in ("Polygon", "MultiPolygon"):
            continue
        if r["name"] == "Brazil":
            br = path(g)
        else:
            nb.append(path(g))
    out = Path(__file__).resolve().parent.parent / "map_geo.json"
    out.write_text(json.dumps({"lon0": LON0, "lat0": LAT0, "sx": SX, "sy": SY,
                               "neighbors": "".join(nb), "brazil": br}), encoding="utf-8")
    print("ok:", out)


if __name__ == "__main__":
    main()
