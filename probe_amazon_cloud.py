# -*- coding: utf-8 -*-
"""Sonda de Amazon desde GitHub Actions: requests, finder y Playwright."""
import requests

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
H = {"User-Agent": UA, "Accept-Language": "es-ES,es;q=0.9"}

try:
    r = requests.get("https://www.amazon.es/s?k=omnibook", headers=H, timeout=25)
    print("REQ amazon search:", r.status_code, len(r.content), flush=True)
except Exception as e:
    print("REQ amazon search: ERROR", type(e).__name__, flush=True)

try:
    import finder
    deals, err = finder.buscar_amazon(
        {"busqueda": "https://www.amazon.es/s?k={q}"}, "omnibook")
    print("FINDER amazon:", len(deals or []), "| err:", err, flush=True)
except Exception as e:
    print("FINDER amazon: ERROR", type(e).__name__, str(e)[:100], flush=True)

try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        ctx = b.new_context(user_agent=UA, locale="es-ES",
                            viewport={"width": 1366, "height": 900},
                            extra_http_headers={"Accept-Language": "es-ES,es;q=0.9"})
        page = ctx.new_page()
        resp = page.goto("https://www.amazon.es/s?k=omnibook",
                         wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(3000)
        html = page.content()
        print("PW amazon search:", resp.status if resp else None, len(html),
              "| resultados:", html.count('data-component-type="s-search-result"'),
              "|", page.title()[:60], flush=True)
        resp = page.goto("https://www.amazon.es/dp/B0F2N91DQ8",
                         wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(3000)
        html = page.content()
        print("PW amazon ficha:", resp.status if resp else None, len(html),
              "| priceToPay:", "priceToPay" in html, "|", page.title()[:60], flush=True)
        b.close()
except Exception as e:
    print("PW amazon: ERROR", type(e).__name__, str(e)[:100], flush=True)
