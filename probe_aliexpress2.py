# -*- coding: utf-8 -*-
"""Extrae productos del JSON embebido de AliExpress."""
import json
import re

import finder

url = "https://es.aliexpress.com/w/wholesale-comedero-gato.html"
r = finder.fetch(url, timeout=25)
html = r.text

m = re.search(r"window\._dida_config_\s*=\s*(\{.*?\});\s*</script>", html, re.S)
print("bloque _dida_config_:", bool(m))
if not m:
    raise SystemExit

data = json.loads(m.group(1))
print("claves:", list(data.keys())[:10])

def buscar(obj, ruta="", prof=0):
    if prof > 6:
        return None
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("itemList", "mods", "items") and isinstance(v, (list, dict)):
                print(f"  encontrado {ruta}.{k}")
                return v
            r = buscar(v, f"{ruta}.{k}", prof + 1)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for i, v in enumerate(obj[:3]):
            r = buscar(v, f"{ruta}[{i}]", prof + 1)
            if r is not None:
                return r
    return None

res = buscar(data)
print("\ntipo:", type(res))
if isinstance(res, list) and res:
    it = res[0]
    print("claves item:", list(it.keys())[:20])
    print(json.dumps(it, ensure_ascii=False)[:800])
elif isinstance(res, dict):
    print("claves dict:", list(res.keys())[:15])
