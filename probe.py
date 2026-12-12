# -*- coding: utf-8 -*-
"""Sonda rápida: comprueba qué tiendas y feeds se pueden consultar."""
import concurrent.futures as cf
import requests

HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-ES,es;q=0.9",
}

SITES = {
    # Generalistas
    "Amazon.es":        "https://www.amazon.es/s?k=robot+aspirador",
    "MediaMarkt":       "https://www.mediamarkt.es/es/search.html?query=robot%20aspirador",
    "PcComponentes":    "https://www.pccomponentes.com/buscar/?query=robot+aspirador",
    "ElCorteInglés":    "https://www.elcorteingles.es/search/?s=robot+aspirador",
    "Carrefour":        "https://www.carrefour.es/search/?q=robot+aspirador",
    "Fnac":             "https://www.fnac.es/SearchResult/ResultList.aspx?Search=robot+aspirador",
    "Worten":           "https://www.worten.es/search?query=robot%20aspirador",
    "LeroyMerlin":      "https://www.leroymerlin.es/search?q=robot+aspirador",
    # Nicho mascotas
    "Tiendanimal":      "https://www.tiendanimal.es/search/?query=piensos+perro",
    "Kiwoko":           "https://www.kiwoko.com/search/?query=piensos+perro",
    "Zooplus":          "https://www.zooplus.es/search?query=piensos+perro",
    "AmazonMascotas":   "https://www.amazon.es/s?k=piensos+perro",
}

FEEDS = {
    "Chollometro":      "https://www.chollometro.com/rss",
    "ChollometroNuevas":"https://www.chollometro.com/rss/nuevas",
    "NotifDeals":       "https://www.notificadordedeals.com/feed",
    "Cholloland":       "https://cholloland.com/feed/",
    "PepperPT":         "https://www.pepper.pt/rss",
}

def probe(item):
    name, url = item
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        body = r.text[:200000]
        has_json = '"price"' in body.lower() or 'data-component-type="s-search-result"' in body
        return f"{name:16} HTTP {r.status_code:4}  bytes={len(r.content):8}  parseable={has_json}"
    except Exception as e:
        return f"{name:16} ERROR  {type(e).__name__}: {str(e)[:80]}"

all_items = list(SITES.items()) + list(FEEDS.items())
with cf.ThreadPoolExecutor(max_workers=10) as ex:
    for line in ex.map(probe, all_items):
        print(line)
