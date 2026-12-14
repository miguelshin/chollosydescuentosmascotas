# -*- coding: utf-8 -*-
"""Sonda: qué tiendas responden por HTTP desde un runner de GitHub Actions."""
import re

import requests

H = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
    "Accept-Language": "es-ES,es;q=0.9",
}


def probar(nombre, url, extra=None, check=None):
    try:
        r = requests.get(url, headers={**H, **(extra or {})}, timeout=25)
        info = check(r) if check else ""
        print(f"RESULTADO {nombre}: HTTP {r.status_code} | bytes {len(r.content)} {info}",
              flush=True)
    except Exception as e:
        print(f"RESULTADO {nombre}: ERROR {type(e).__name__}: {e}", flush=True)


probar("pccomponentes-buscar",
       "https://www.pccomponentes.com/buscar/?query=omnibook",
       {"Referer": "https://www.pccomponentes.com/"},
       lambda r: f"| productos={r.text.count('data-product-name')}")
probar("pccomponentes-home", "https://www.pccomponentes.com/")
probar("mediamarkt-buscar",
       "https://www.mediamarkt.es/es/search.html?query=omnibook",
       None, lambda r: f"| productos={r.text.count('/es/product/')}")
probar("game-buscar", "https://www.game.es/buscar/omnibook",
       None, lambda r: f"| articulos={r.text.count('<article')}")
probar("amazon-buscar", "https://www.amazon.es/s?k=omnibook",
       None, lambda r: f"| precios={len(re.findall(r'[0-9]+,[0-9]{2}', r.text))}")
probar("miravia-buscar", "https://www.miravia.es/search?q=omnibook",
       None, lambda r: f"| jsonld={'ld+json' in r.text}")
probar("chollometro-buscar", "https://www.chollometro.com/search?q=omnibook",
       None, lambda r: f"| tarjetas={r.text.count('threadListCard')}")
