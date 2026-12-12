# -*- coding: utf-8 -*-
"""Sonda de tiendas de mascotas: ¿responden? ¿dónde está su buscador? ¿tienen programa de afiliados?"""
import concurrent.futures as cf
import re
import requests

HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-ES,es;q=0.9",
}

STORES = {
    "tiendanimal.es": {
        "home": "https://www.tiendanimal.es/",
        "search": ["https://www.tiendanimal.es/busqueda?q=pienso", "https://www.tiendanimal.es/?s=pienso"],
    },
    "barakaldotiendaveterinaria.es": {
        "home": "https://barakaldotiendaveterinaria.es/",
        "search": ["https://barakaldotiendaveterinaria.es/?s=pienso",
                   "https://barakaldotiendaveterinaria.es/busqueda?query=pienso",
                   "https://barakaldotiendaveterinaria.es/search?query=pienso"],
    },
    "medpets.es": {
        "home": "https://www.medpets.es/",
        "search": ["https://www.medpets.es/search?query=pienso", "https://www.medpets.es/?s=pienso",
                   "https://www.medpets.es/buscar?query=pienso"],
    },
    "kiwoko.com": {
        "home": "https://www.kiwoko.com/",
        "search": ["https://www.kiwoko.com/busqueda?query=pienso", "https://www.kiwoko.com/?s=pienso"],
    },
    "nutritienda.com": {
        "home": "https://www.nutritienda.com/",
        "search": ["https://www.nutritienda.com/search?query=pienso", "https://www.nutritienda.com/?s=pienso",
                   "https://www.nutritienda.com/busqueda?query=pienso"],
    },
    "tupienso.com": {
        "home": "https://tupienso.com/",
        "search": ["https://tupienso.com/search?query=pienso", "https://tupienso.com/?s=pienso",
                   "https://tupienso.com/busqueda?query=pienso"],
    },
    "supienso.com": {
        "home": "https://supienso.com/",
        "search": ["https://supienso.com/search?query=pienso", "https://supienso.com/?s=pienso",
                   "https://supienso.com/busqueda?query=pienso"],
    },
}

AFF_URLS = ["/afiliados", "/afiliado", "/affiliate", "/affiliates", "/partners",
            "/programa-de-afiliados", "/asociados"]
AFF_RE = re.compile(r"afiliad|affiliate|programa de asociad|partners?\s*program", re.I)


def probe_store(name, cfg):
    lines = [f"===== {name} ====="]
    # Home
    try:
        r = requests.get(cfg["home"], headers=HEADERS, timeout=15)
        aff = bool(AFF_RE.search(r.text))
        lines.append(f"  home: HTTP {r.status_code}  ({len(r.content)} bytes)  menciones_afiliados={aff}")
        # busca enlaces a posibles páginas de afiliados
        links = set(re.findall(r'href="(https?://[^"]*(?:afiliad|affiliat|partner|asociad)[^"]*)"', r.text, re.I))
        for l in sorted(links)[:5]:
            lines.append(f"    link_afiliados: {l}")
    except Exception as e:
        lines.append(f"  home: ERROR {type(e).__name__}")
    # Busquedas
    for u in cfg["search"]:
        try:
            r = requests.get(u, headers=HEADERS, timeout=15)
            txt = r.text.lower()
            price_hits = len(re.findall(r"\d+[.,]\d{2}\s*€", r.text))
            prod = ("producto" in txt or "product" in txt or "pienso" in txt)
            lines.append(f"  search: HTTP {r.status_code} {u}  precios={price_hits}  productish={prod}")
        except Exception as e:
            lines.append(f"  search: ERROR {type(e).__name__} {u}")
        break  # solo la primera por ahora; se mira luego cuál funciona
    return "\n".join(lines)


with cf.ThreadPoolExecutor(max_workers=7) as ex:
    futures = [ex.submit(probe_store, n, c) for n, c in STORES.items()]
    for f in futures:
        print("\n".join(f.result()))
