# -*- coding: utf-8 -*-
"""Extrae los títulos de resultados del buscador de Chollometro."""
import json
import re

import finder

r = finder.fetch("https://www.chollometro.com/search?q=monopoly+nintendo+switch")
m = re.search(r"window\.__INITIAL_STATE__\s*=\s*(\{.*?\});", r.text, re.S)
print("INITIAL_STATE:", bool(m))
if not m:
    raise SystemExit

datos = json.loads(m.group(1))
print("claves raíz:", list(datos.keys())[:10])

def buscar_titulos(obj, ruta="", prof=0, salida=None):
    if salida is None:
        salida = []
    if prof > 6:
        return salida
    if isinstance(obj, dict):
        if "title" in obj and isinstance(obj["title"], str) and len(obj["title"]) > 10:
            salida.append((ruta, obj["title"][:80]))
        for k, v in obj.items():
            buscar_titulos(v, f"{ruta}.{k}", prof + 1, salida)
    elif isinstance(obj, list):
        for i, v in enumerate(obj[:30]):
            buscar_titulos(v, f"{ruta}[{i}]", prof + 1, salida)
    return salida

titulos = buscar_titulos(datos)
print("títulos encontrados:", len(titulos))
for ruta, t in titulos[:10]:
    print("  ", t)
