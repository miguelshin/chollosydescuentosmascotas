# -*- coding: utf-8 -*-
"""Comprueba si el ID de sitio de Tradedoubler genera un enlace válido."""
from urllib.parse import quote

import requests

SITE_ID = "3512836"
PROGRAMA = "231187"          # Kiwoko
DESTINO = "https://www.kiwoko.com/"

h = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"}

variantes = [
    ("clk", f"https://clk.tradedoubler.com/click?p={PROGRAMA}&a={SITE_ID}&url={quote(DESTINO, safe='')}"),
    ("track", f"https://track.tradedoubler.com/click?p={PROGRAMA}&a={SITE_ID}&url={quote(DESTINO, safe='')}"),
    ("imp", f"https://clk.tradedoubler.com/click?p({PROGRAMA})a({SITE_ID})url({DESTINO})"),
]

for nombre, url in variantes:
    try:
        r = requests.get(url, headers=h, allow_redirects=False, timeout=20)
        loc = r.headers.get("Location", "")
        print(f"{nombre:6} HTTP {r.status_code} · Location: {loc[:110] or '(ninguna)'}")
        if r.status_code == 200:
            texto = r.text.lower()
            pistas = [p for p in ("invalid", "error", "not found", "unauthor")
                      if p in texto]
            print("       cuerpo:", len(r.text), "| pistas:", pistas or "ninguna")
    except Exception as e:
        print(f"{nombre:6} ERROR {type(e).__name__}: {e}")
