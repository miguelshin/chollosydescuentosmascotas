# -*- coding: utf-8 -*-
"""Inspecciona la estructura real de los resultados de PcComponentes."""
import re
import requests
from bs4 import BeautifulSoup

H = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-ES,es;q=0.9",
    "Referer": "https://www.pccomponentes.com/",
}

r = requests.get("https://www.pccomponentes.com/buscar/?query=freidora+aire", headers=H, timeout=20)
print("HTTP", r.status_code, "| encoding:", r.encoding, "| apparent:", r.apparent_encoding,
      "| len:", len(r.content))
if r.status_code != 200:
    raise SystemExit

soup = BeautifulSoup(r.text, "html.parser")

# ¿Cómo es una tarjeta de producto?
for sel in ["article", "[data-product-name]", "[data-testid*=product]",
            "a[data-*]", ".product-card", "[class*=product]"]:
    els = soup.select(sel)
    if els:
        print(f"{sel}: {len(els)}")

# Busca enlaces de producto (suelen llevar /p/ o slug-/código)
links = soup.select('a[href*=".html"]')
print("enlaces .html:", len(links))
if links:
    a = links[0]
    print("\n-- primer enlace --")
    print("href:", a["href"][:120])
    print("texto:", a.get_text(" ", strip=True)[:100])
    # sube hasta el contenedor tarjeta
    padre = a
    for _ in range(5):
        padre = padre.parent
        if padre is None:
            break
        cls = padre.get("class")
        if cls and any("product" in c or "card" in c or "item" in c for c in cls):
            print("contenedor:", padre.name, cls)
            html = str(padre)
            print(html[:2500])
            break

# Busca el patrón de precio habitual de PcComponentes
print("\n-- contextos de precio con 'data-product-price' o clase price --")
for m in list(re.finditer(r'data-[a-z-]*price[a-z-]*="[^"]+"', r.text))[:5]:
    i = max(0, m.start() - 200)
    print("  ...", r.text[i:m.end() + 50].replace("\n", " ")[-350:])
    print("  ---")
