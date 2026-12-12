# -*- coding: utf-8 -*-
"""
Navegador real (Playwright) para tiendas protegidas por Cloudflare
o que cargan los productos con JavaScript.

Se reutilizará también para publicar en Chollometro (que necesita login).
"""
from contextlib import contextmanager

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")


def disponible():
    return sync_playwright is not None


@contextmanager
def navegador(visible=False):
    """Context manager que devuelve (browser, page)."""
    if not disponible():
        raise RuntimeError("Playwright no está instalado: pip install playwright "
                           "&& python -m playwright install chromium")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not visible)
        contexto = browser.new_context(
            user_agent=UA,
            locale="es-ES",
            viewport={"width": 1366, "height": 900},
            extra_http_headers={"Accept-Language": "es-ES,es;q=0.9"},
        )
        page = contexto.new_page()
        try:
            yield browser, page
        finally:
            contexto.close()
            browser.close()


def fetch_html(url, esperar=None, timeout_ms=30000, scroll=True):
    """Abre la URL en Chromium y devuelve el HTML ya renderizado.
    esperar: selector CSS que debe aparecer antes de devolver el HTML."""
    with navegador() as (_, page):
        page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
        if esperar:
            try:
                page.wait_for_selector(esperar, timeout=timeout_ms)
            except Exception:
                pass  # devolvemos lo que haya
        if scroll:
            # desplazamiento para forzar la carga de las tarjetas perezosas
            for _ in range(4):
                page.mouse.wheel(0, 1200)
                page.wait_for_timeout(400)
        return page.content()


if __name__ == "__main__":
    html = fetch_html("https://www.pccomponentes.com/buscar/?query=freidora+aire",
                      esperar='a[data-product-name]')
    print("bytes:", len(html), "| productos:",
          html.count("data-product-name"))
