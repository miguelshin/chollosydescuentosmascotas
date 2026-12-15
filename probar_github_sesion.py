# -*- coding: utf-8 -*-
"""¿Hay sesión de GitHub en el Chrome del worker?"""
import re

import puente

r = puente.enviar("html_url", url="https://github.com/settings/personal-access-tokens",
                  espera_ms=5000, espera=180)
d = r.get("data") or {}
url = d.get("url") or ""
html = d.get("html") or ""
titulo = (re.search(r"<title[^>]*>(.*?)</title>", html, re.S) or [None, ""])[1][:90]
print("ok:", r.get("ok"), "| url:", url[:100])
print("titulo:", titulo)
print("login?:", "/login" in url, "| sign in?:", "Sign in" in html[:5000])
print("menciona token:", "personal access token" in html.lower())
