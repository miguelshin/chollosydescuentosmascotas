# -*- coding: utf-8 -*-
"""Prueba PcComponentes con sesión (cookies de la home) y comprueba el marcado."""
import re
import time
import requests
from bs4 import BeautifulSoup

H = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-ES,es;q=0.9",
}

s = requests.Session()
s.headers.update(H)

r1 = s.get("https://www.pccomponentes.com/", timeout=20)
print("home:", r1.status_code, "| cookies:", list(s.cookies.keys()))
time.sleep(1.5)

r = s.get("https://www.pccomponentes.com/buscar/?query=freidora+aire", timeout=20)
print("busqueda:", r.status_code, "| len:", len(r.content))
if r.status_code != 200:
    raise SystemExit

soup = BeautifulSoup(r.text, "html.parser")
print("titulo pagina:", (soup.title.string or "")[:80] if soup.title else None)

# tarjetas
for sel in ["article", "[data-product-name]", "[class*=product-card]",
            "[class*=ProductCard]", "a[href$='.html']"]:
    els = soup.select(sel)
    if els:
        print(f"  {sel}: {len(els)}")

# primer enlace a producto con su contexto
a = soup.select_one("a[href*='.html']")
if a:
    print("\nenlace:", a["href"][:110])
    print("texto:", a.get_text(" ", strip=True)[:80])
    padre = a
    for _ in range(6):
        padre = padre.parent
        if padre is None:
            break
        cls = padre.get("class") or []
        if any(re.search(r"product|card|item", c, re.I) for c in cls):
            print("contenedor:", padre.name, cls)
            print(str(padre)[:2000])
            break
