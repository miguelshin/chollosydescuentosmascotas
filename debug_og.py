# -*- coding: utf-8 -*-
"""Depurar por qué no sale og:image en Kiwoko/Tiendanimal."""
import re
import finder

urls = {
    "kiwoko": "https://www.kiwoko.com/perros/comida-para-perros/pienso-seco-para-perros/pienso-sin-cereales/true-origins-pure-adult-pollo-no-grain-pienso-para-perros/TRF88963_M.html",
}
for nombre, u in urls.items():
    r = finder.fetch(u)
    print(f"{nombre}: HTTP {r.status_code} len={len(r.content)}")
    for pat in [r'property=["\']og:image["\']',
                r'name=["\']og:image["\']',
                r'twitter:image',
                r'"image":\s*"https?://',
                r'itemprop="image"']:
        m = re.findall(pat, r.text, re.I)
        print(f"   {pat}: {len(m)}")
    m = re.search(r'<meta[^>]+og:image[^>]*>', r.text, re.I)
    print("   meta og:image:", (m.group(0)[:200] if m else None))
    if not m:
        i = r.text.lower().find("og:image")
        print("   contexto:", r.text[max(0, i - 120):i + 200].replace("\n", " ") if i >= 0 else "no aparece")
