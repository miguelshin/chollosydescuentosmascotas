# -*- coding: utf-8 -*-
"""Comprobar si con Playwright sí se obtiene la imagen de Amazon."""
import re

import browser
import finder

url = "https://www.amazon.es/dp/B0BCKHQGJN"

print("1) requests simple:")
r = finder.fetch(url)
print("   HTTP", r.status_code, "len", len(r.content))
m = re.search(r'property="og:image"[^>]*content="([^"]+)"', r.text)
print("   og:image:", m.group(1)[:80] if m else None)

print("\n2) con navegador:")
html = browser.fetch_html(url, esperar="#landingImage, #imgTagWrapperId img")
m = re.search(r'property="og:image"[^>]*content="([^"]+)"', html)
print("   og:image:", m.group(1)[:80] if m else None)
m2 = re.search(r'id="landingImage"[^>]+src="([^"]+)"', html)
print("   landingImage:", m2.group(1)[:80] if m2 else None)
