# -*- coding: utf-8 -*-
"""
Busca juegos/accesorios de Switch 2 con bajada real en precioreal y comprueba
cada candidato con `revisar` (duplicado en Chollometro + buena oferta).

Uso:
    python chollos_switch2.py            # lista candidatos
    python chollos_switch2.py --proponer # propone el mejor por Telegram
"""
import argparse
import re

from bs4 import BeautifulSoup

import finder
import revisar

CATEGORIAS = [
    "juegos-de-nintendo-switch",
    "accesorios-para-nintendo",
    "videojuegos",
    "mandos",
]
PAGINAS = 3
MIN_PCT = 15


def _num(t):
    return finder.to_float(t)


def parsear(url):
    """Productos de una página de categoría de precioreal."""
    r = finder.fetch(url, timeout=30)
    if r.status_code != 200:
        return []
    soup = BeautifulSoup(r.text, "html.parser")
    out = []
    for art in soup.select("article.sf-product-card"):
        a = art.select_one("a.sf-card-main[href]")
        if not a:
            continue
        nombre = art.get("data-name") or ""
        h2 = art.select_one("h2")
        if not nombre and h2:
            nombre = h2.get_text(" ", strip=True)
        texto = re.sub(r"\s+", " ", art.get_text(" ", strip=True))
        pct_m = re.search(r"(\d+)\s*%\s*por debajo de lo habitual", texto, re.I)
        pct = int(pct_m.group(1)) if pct_m else None
        precio = _num((art.select_one("[data-card-price] strong") or {}).get_text()
                      if art.select_one("[data-card-price] strong") else None)

        variantes = []
        for opt in art.select("select[data-card-variant] option"):
            u = opt.get("data-href") or ""
            if u.startswith("/"):
                u = "https://www.precioreal.com" + u
            variantes.append({
                "etiqueta": opt.get_text(" ", strip=True),
                "url": u,
                "precio": _num(opt.get("data-price")),
                "desde": opt.get("data-caption"),
            })

        out.append({
            "nombre": nombre,
            "url": "https://www.precioreal.com" + a["href"],
            "precio": precio,
            "pct": pct,
            "en_chollometro": "en chollometro" in texto.lower(),
            "variantes": variantes,
            "texto": texto[:300],
        })
    return out


def es_switch2(p):
    return any("switch 2" in (v["etiqueta"] or "").lower() for v in p["variantes"]) \
        or "switch 2" in (p["nombre"] or "").lower()


def variante_switch2(p):
    for v in p["variantes"]:
        if "switch 2" in (v["etiqueta"] or "").lower():
            return v
    return None


def candidatos(min_pct=MIN_PCT):
    vistos, lista = set(), []
    for cat in CATEGORIAS:
        for pag in range(1, PAGINAS + 1):
            url = f"https://www.precioreal.com/comparador/categorias/{cat}"
            if pag > 1:
                url += f"?pagina={pag}"
            try:
                prods = parsear(url)
            except Exception:
                continue
            for p in prods:
                if p["url"] in vistos:
                    continue
                vistos.add(p["url"])
                if not es_switch2(p):
                    continue
                if p["en_chollometro"]:
                    continue
                if (p["pct"] or 0) < min_pct:
                    continue
                v = variante_switch2(p)
                lista.append({**p, "variante": v,
                              "precio_var": (v or {}).get("precio") or p["precio"],
                              "url_var": (v or {}).get("url") or p["url"]})
    lista.sort(key=lambda p: -(p["pct"] or 0))
    return lista


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proponer", action="store_true")
    ap.add_argument("--min", type=int, default=MIN_PCT)
    args = ap.parse_args()

    cands = candidatos(args.min)
    print(f"candidatos Switch 2 con >={args.min}% de bajada: {len(cands)}\n")
    for p in cands[:15]:
        print(f"-{p['pct']}% {p['precio_var']:>7.2f} € | {p['nombre'][:60]}")
        print(f"   {p['url_var'][:110]}")

    if not args.proponer:
        return

    for p in cands:
        chk = revisar.revisar(p["nombre"], p["url_var"], p["precio_var"] or 0,
                              url_precioreal=p["url_var"], categoria="gaming")
        print(f"\n== {p['nombre'][:55]} ==")
        print(("✅ " if chk["ok"] else "❌ ") + chk["texto"].replace("\n", " | "))
        if chk["ok"]:
            print("elegido para proponer")
            return p, chk
    print("\nningún candidato válido")


if __name__ == "__main__":
    main()
