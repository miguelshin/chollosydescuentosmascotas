# -*- coding: utf-8 -*-
"""Estructura real de las tarjetas de PcComponentes (con encoding corregido)."""
import re
import finder
from bs4 import BeautifulSoup

r = finder.fetch("https://www.pccomponentes.com/buscar/?query=freidora+aire",
                 referer="https://www.pccomponentes.com/")
print("HTTP", r.status_code, "| enc:", r.encoding, "| len:", len(r.content))
if r.status_code != 200:
    raise SystemExit

soup = BeautifulSoup(r.text, "html.parser")
print("titulo:", (soup.title.string or "")[:70])

for sel in ['a[href*="/p/"]', "article", '[data-product-name]',
            '[class*="product-card"]', '[class*="ProductCard"]', "h3"]:
    print(f"  {sel}: {len(soup.select(sel))}")

a = soup.select_one('a[href*="/p/"]')
print("\nenlace:", (a.get("href") or "")[:100])
print("texto:", a.get_text(" ", strip=True)[:90])

# sube buscando contenedor con varios precios
nodo = a
for nivel in range(10):
    nodo = nodo.parent
    if nodo is None:
        break
    precios = nodo.select('[class*="price"], [data-price]')
    enlaces = nodo.select('a[href*="/p/"]')
    if precios and len(enlaces) <= 2:
        print(f"\nnivel {nivel}: <{nodo.name}> precios={len(precios)} enlaces={len(enlaces)}")
        for p in precios[:6]:
            cls = " ".join(p.get("class") or [])[:70]
            print(f"   <{p.name} class='{cls}'> -> {p.get_text(' ', strip=True)[:50]!r}")
        break
