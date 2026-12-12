# -*- coding: utf-8 -*-
"""Precio de una oferta concreta de Chollometro (para comparar duplicados)."""
import re

import finder

URLS = {
    "MySims": "https://www.chollometro.com/ofertas/nintendo-switch-mysims-cozy-bundle-1967960",
}

for nombre, url in URLS.items():
    r = finder.fetch(url)
    print(f"{nombre}: HTTP {r.status_code} · {len(r.content)} bytes")
    if r.status_code == 200:
        texto = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", r.text))
        importes = re.findall(r"\d{1,3}[.,]\d{2}\s*€", texto)[:6]
        print("  importes:", importes)
        i = texto.find("Publicado")
        print("  fecha:", texto[i:i + 40] if i > 0 else "?")
