# -*- coding: utf-8 -*-
"""¿Hay sesión en cron-job.org en el Chrome del worker?"""
import re

import puente

r = puente.enviar("html_url", url="https://cron-job.org/en/members/",
                  espera_ms=5000, espera=180)
d = r.get("data") or {}
url = d.get("url") or ""
html = d.get("html") or ""
titulo = (re.search(r"<title[^>]*>(.*?)</title>", html, re.S) or [None, ""])[1][:90]
print("ok:", r.get("ok"), "| url:", url[:110])
print("titulo:", titulo)
print("login?:", "/login" in url or "sign in" in html[:6000].lower())
print("dashboard?:", "cronjobs" in html.lower() or "new cronjob" in html.lower())
