# -*- coding: utf-8 -*-
"""Prueba el buscador de Chollometro para detectar duplicados."""
import re

import finder

consulta = "monopoly nintendo switch"
for url in (
    f"https://www.chollometro.com/search?q={consulta.replace(' ', '+')}",
    f"https://www.chollometro.com/buscar?q={consulta.replace(' ', '+')}",
):
    r = finder.fetch(url)
    print(f"{url[:60]} -> HTTP {r.status_code} · {len(r.content)} bytes")
    if r.status_code == 200:
        texto = re.sub(r"<[^>]+>", " ", r.text)
        texto = re.sub(r"\s+", " ", texto)
        print("   ¿aparece 'monopoly'?", "monopoly" in texto.lower())
        m = re.findall(r"(Monopoly[^|]{0,60})", texto, re.I)
        for x in m[:5]:
            print("   -", x[:70])
