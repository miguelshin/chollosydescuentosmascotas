# -*- coding: utf-8 -*-
"""Comprueba que el enlace de Awin con tu publisher ID se resuelve."""
import requests
import yaml
from pathlib import Path

import afiliados

cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
af = cfg["afiliados"]

oferta = {"tienda": "pccomponentes",
          "url": "https://www.pccomponentes.com/buscar/?query=pienso"}
link = afiliados.con_afiliado(oferta, af)
print("Enlace generado:")
print(" ", link[:140])

r = requests.get(link, allow_redirects=False, timeout=20,
                 headers={"User-Agent": "Mozilla/5.0"})
print("\nHTTP:", r.status_code)
loc = r.headers.get("Location", "")
print("Redirige a:", loc[:150] or "(sin redirección)")

if r.status_code in (301, 302, 303, 307):
    print("\n✅ El enlace de Awin funciona con ese publisher ID "
          "(el seguimiento está activo).")
elif "invalid" in r.text.lower() or "error" in r.text.lower():
    print("\n⚠️ Awin responde con error: revisa el publisher ID.")
else:
    print("\nℹ️ Awin respondió, pero conviene confirmarlo en tu panel.")
