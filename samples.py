# -*- coding: utf-8 -*-
"""Descarga muestras HTML de cada tienda para inspeccionar su estructura."""
import os
import requests

HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-ES,es;q=0.9",
}

URLS = {
    "amazon":      "https://www.amazon.es/s?k=piensos+perro",
    "mediamarkt":  "https://www.mediamarkt.es/es/search.html?query=piensos%20perro",
    "pccomponentes": "https://www.pccomponentes.com/buscar/?query=piensos+perro",
    "kiwoko":      "https://www.kiwoko.com/busqueda?query=pienso",
    "tiendanimal": "https://www.tiendanimal.es/?s=pienso",
    "zooplus":     "https://www.zooplus.es/search?query=piensos+perro",
}

os.makedirs("data/samples", exist_ok=True)
for name, url in URLS.items():
    try:
        r = requests.get(url, headers=HEADERS, timeout=20)
        with open(f"data/samples/{name}.html", "w", encoding="utf-8") as f:
            f.write(r.text)
        print(f"{name:14} HTTP {r.status_code}  {len(r.content)} bytes")
    except Exception as e:
        print(f"{name:14} ERROR {e}")
