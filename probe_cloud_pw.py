# -*- coding: utf-8 -*-
"""Sonda con Playwright headless desde el runner de GitHub Actions."""
from playwright.sync_api import sync_playwright

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

URLS = [
    ("pccomponentes", "https://www.pccomponentes.com/buscar/?query=omnibook"),
    ("mediamarkt", "https://www.mediamarkt.es/es/search.html?query=omnibook"),
    ("amazon", "https://www.amazon.es/s?k=omnibook"),
    ("miravia", "https://www.miravia.es/search?q=omnibook"),
    ("game", "https://www.game.es/buscar/omnibook"),
    ("chollometro", "https://www.chollometro.com/search?q=omnibook"),
]

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(user_agent=UA, locale="es-ES",
                        viewport={"width": 1366, "height": 900},
                        extra_http_headers={"Accept-Language": "es-ES,es;q=0.9"})
    page = ctx.new_page()
    for nombre, url in URLS:
        try:
            resp = page.goto(url, wait_until="domcontentloaded", timeout=45000)
            page.wait_for_timeout(4000)
            html = page.content()
            print(f"PW {nombre}: status={resp.status if resp else None} "
                  f"bytes={len(html)} title={page.title()[:55]!r}", flush=True)
        except Exception as e:
            print(f"PW {nombre}: ERROR {type(e).__name__}: {str(e)[:80]}", flush=True)
    b.close()
