# -*- coding: utf-8 -*-
"""Abre un enlace de Tradedoubler en Chromium y comprueba dónde acaba."""
from urllib.parse import quote

import browser

SITE_ID = "3512836"
PROGRAMA = "231187"      # Kiwoko
DESTINO = "https://www.kiwoko.com/"
link = (f"https://clk.tradedoubler.com/click?p={PROGRAMA}&a={SITE_ID}"
        f"&url={quote(DESTINO, safe='')}")

with browser.navegador() as (_, page):
    page.goto(link, wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(4000)
    print("URL final:", page.url[:160])
    print("título:", (page.title() or "")[:100])
    print("\nes tracking de TD:", "tduid" in page.url or "tradedoubler" in page.url)
