# -*- coding: utf-8 -*-
"""Prueba endpoints habituales de la API interna de Chollometro."""
import json

import finder

RUTAS = [
    "/api/",
    "/api/search?q=monopoly",
    "/api/v1/search?q=monopoly",
    "/api/threads?q=monopoly",
    "/api/v2/search?q=monopoly",
    "/api/ofertas?q=monopoly",
    "/api/topics?q=monopoly",
]

for ruta in RUTAS:
    try:
        r = finder.fetch("https://www.chollometro.com" + ruta)
        ct = r.headers.get("content-type", "")
        tipo = "JSON" if "json" in ct else ct[:20]
        print(f"{ruta:32} HTTP {r.status_code} · {tipo} · {len(r.content)} bytes")
        if "json" in ct and r.status_code == 200:
            print("   muestra:", r.text[:150])
    except Exception as e:
        print(f"{ruta:32} ERROR {type(e).__name__}")
