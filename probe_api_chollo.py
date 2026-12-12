# -*- coding: utf-8 -*-
"""Busca endpoints de API interna en el HTML/JS de Chollometro."""
import re

import finder

r = finder.fetch("https://www.chollometro.com/")
html = r.text
print("HTML:", len(html), "bytes")

# endpoints en el HTML
apis = set(re.findall(r'"(/[a-z0-9_\-/]*api[a-z0-9_\-/]*)"', html, re.I))
print("rutas con 'api' en HTML:", len(apis))
for a in sorted(apis)[:15]:
    print("  ", a)

# bundles JS
js = re.findall(r'src="(/assets/[^"]+\.js)"', html)
print("\nbundles JS:", len(js))
for src in js[:5]:
    try:
        rr = finder.fetch("https://www.chollometro.com" + src)
        encontrados = set(re.findall(r'["\'](/api/[a-z0-9_\-/{}.]+)["\']', rr.text))
        if encontrados:
            print(f"  {src[:40]} -> {len(encontrados)} endpoints")
            for e in sorted(encontrados)[:10]:
                print("     ", e)
    except Exception as e:
        print(f"  {src[:40]} error {type(e).__name__}")
