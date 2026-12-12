# -*- coding: utf-8 -*-
"""Busca en el estado precargado de MediaMarkt los datos de precio/descuento."""
import json
import re
from pathlib import Path

html = Path("data/samples/mediamarkt.html").read_text(encoding="utf-8")

# Localiza window.__PRELOADED_STATE__ = {...};
m = re.search(r"window\.__PRELOADED_STATE__\s*=\s*(\{.*?\});\s*</script>", html, re.S)
if not m:
    m = re.search(r"window\.__PRELOADED_STATE__\s*=\s*(\{.*)", html, re.S)
if not m:
    print("No se encontró __PRELOADED_STATE__")
    raise SystemExit

raw = m.group(1)
# Intenta parsear directamente y si falla, recorta hasta que cuadre
data = None
for fin in range(len(raw), max(len(raw) - 200000, 0), -20000):
    try:
        data = json.loads(raw[:fin])
        break
    except Exception:
        continue
if data is None:
    # prueba con decoder incremental
    dec = json.JSONDecoder()
    try:
        data, _ = dec.raw_decode(raw)
    except Exception as e:
        print("JSON no parseable:", str(e)[:200])
        raise SystemExit

print("claves raíz:", list(data.keys()))

def buscar(obj, ruta="", profundidad=0):
    if profundidad > 4:
        return
    if isinstance(obj, dict):
        claves = list(obj.keys())
        if any(k in claves for k in ("price", "salesPrice", "basePrice")) and \
           any(k in claves for k in ("name", "title", "productName")):
            print(f"\n== posible producto en {ruta} ==")
            for k in claves[:25]:
                v = obj[k]
                if isinstance(v, (dict, list)):
                    v = str(v)[:200]
                print(f"   {k}: {str(v)[:120]}")
            return
        for k, v in obj.items():
            buscar(v, f"{ruta}.{k}", profundidad + 1)
    elif isinstance(obj, list) and obj:
        buscar(obj[0], f"{ruta}[0]", profundidad + 1)

buscar(data)
