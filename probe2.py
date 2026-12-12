# -*- coding: utf-8 -*-
"""Sonda 2: verificar Amazon, buscar rutas de búsqueda correctas y feeds alternativos."""
import concurrent.futures as cf
import re
import requests

HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-ES,es;q=0.9",
}

def fetch(url, n=400000):
    r = requests.get(url, headers=HEADERS, timeout=15)
    return r.status_code, r.text[:n]

def check_amazon():
    code, txt = fetch("https://www.amazon.es/s?k=robot+aspirador", 600000)
    markers = {
        "resultados": 'data-component-type="s-search-result"' in txt,
        "captcha": "captcha" in txt.lower() or "Para navegar, habilita JavaScript" in txt,
        "precios_eur": len(re.findall(r"\d+[.,]\d{2}\s*€|€\s*\d", txt)),
    }
    return f"Amazon      HTTP {code} {markers}"

def find_search_path(name, home, candidates):
    out = []
    for u in candidates:
        try:
            code, txt = fetch(u, 120000)
            good = any(k in txt.lower() for k in ["producto", "result", "pienso", "€", "busqueda", "search"])
            out.append(f"{name} {u} -> {code} len={len(txt)}")
        except Exception as e:
            out.append(f"{name} {u} -> {type(e).__name__}")
    return out

def check_feed(name, url):
    try:
        code, txt = fetch(url, 60000)
        n_items = txt.count("<item>") + txt.count("<entry>")
        return f"{name:18} HTTP {code} items={n_items}"
    except Exception as e:
        return f"{name:18} ERROR {type(e).__name__}"

tasks = [check_amazon]

# Rutas candidatas de búsqueda en tiendas de mascotas
tasks.append(lambda: find_search_path("Tiendanimal", "", [
    "https://www.tiendanimal.es/busqueda?query=pienso",
    "https://www.tiendanimal.es/search?query=pienso",
    "https://www.tiendanimal.es/?s=pienso",
    "https://www.tiendanimal.es/resultados?query=pienso",
]))
tasks.append(lambda: find_search_path("Kiwoko", "", [
    "https://www.kiwoko.com/busqueda?query=pienso",
    "https://www.kiwoko.com/search?query=pienso",
    "https://www.kiwoko.com/?s=pienso",
    "https://www.kiwoko.com/search?q=pienso",
]))

FEEDS = {
    "ChollometroRSS":   "https://www.chollometro.com/rss",
    "PepperES":         "https://www.pepper.es/rss",
    "ChiringuitoGaming":"https://www.chiringuitogaming.com/feed/",
    "ChollometroOf":    "https://www.chollometro.com/ofertas.rss",
    "NotifDeals":       "https://notificadordedeals.com/feed/",
    "Chollista":        "https://www.chollista.com/feed/",
    "DealsChollos":     "https://chollosyofertas.com/feed/",
}
for k, v in FEEDS.items():
    tasks.append(lambda k=k, v=v: check_feed(k, v))

with cf.ThreadPoolExecutor(max_workers=8) as ex:
    for res in ex.map(lambda t: t(), tasks):
        if isinstance(res, list):
            print("\n".join(res))
        else:
            print(res)
