# -*- coding: utf-8 -*-
"""Prueba URLs de cron-job.org para ver si hay sesión."""
import re

import puente

for url in ("https://cron-job.org/en/", "https://console.cron-job.org/",
            "https://console.cron-job.org/login"):
    r = puente.enviar("html_url", url=url, espera_ms=5000, espera=180)
    d = r.get("data") or {}
    final = d.get("url") or ""
    html = d.get("html") or ""
    titulo = (re.search(r"<title[^>]*>(.*?)</title>", html, re.S) or [None, ""])[1][:80]
    print(url, "->", final[:80], "|", titulo)
    print("   login form:", "login" in html[:8000].lower(), "| dashboard:",
          "logout" in html.lower() or "new cronjob" in html.lower())
