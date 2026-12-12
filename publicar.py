# -*- coding: utf-8 -*-
"""
Publica en tu canal de Telegram las ofertas aprobadas.

Requisitos:
  - El bot debe ser ADMINISTRADOR del canal (con permiso para publicar).
  - En config.yaml: telegram.canal_nicho y/o telegram.canal_general
    con el @usuario del canal (ej. "@chollos_mascotas").

Uso:
    python publicar.py            # publica las aprobadas no publicadas
    python publicar.py --simular  # muestra lo que enviaría, sin publicar
"""
import argparse
import json
import sys
import time
from pathlib import Path

import requests
import yaml

BASE = Path(__file__).parent
PENDING = BASE / "data" / "pending.json"
API = "https://api.telegram.org/bot{token}/{metodo}"


def cargar_config():
    cfg = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
    tg = cfg.get("telegram") or {}
    token = (tg.get("bot_token") or "").strip()
    canales = {
        "nicho": (tg.get("canal_nicho") or "").strip(),
        "general": (tg.get("canal_general") or "").strip(),
    }
    if not token or "PEGA_AQUI" in token:
        sys.exit("❌ Falta telegram.bot_token en config.yaml")
    return token, canales, (cfg.get("afiliados") or {})


def texto_publicacion(d, afiliados=None):
    """Texto para el canal (delega en plantilla.py, con más gancho)."""
    import plantilla
    return plantilla.texto_publicacion(d, afiliados)


def publicar_en(token, canal, texto, imagen=None):
    """Publica en el canal: como foto si hay imagen, si no como texto.
    Devuelve (ok, respuesta)."""
    if imagen:
        r = requests.post(API.format(token=token, metodo="sendPhoto"),
                          json={"chat_id": canal, "photo": imagen,
                                "caption": texto, "parse_mode": "HTML"},
                          timeout=30)
        if r.status_code == 200:
            return True, r
        print(f"⚠️ foto falló ({r.status_code}), se envía texto")
    r = requests.post(API.format(token=token, metodo="sendMessage"),
                      json={"chat_id": canal, "text": texto,
                            "parse_mode": "HTML"}, timeout=20)
    return r.status_code == 200, r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--simular", action="store_true")
    args = ap.parse_args()

    token, canales, afiliados = cargar_config()
    if not PENDING.exists():
        sys.exit("No hay ofertas: ejecuta 'python finder.py' y 'python aprobar.py'.")
    ofertas = json.loads(PENDING.read_text(encoding="utf-8"))

    a_publicar = [d for d in ofertas
                  if d.get("estado") == "aprobada" and not d.get("publicada")]
    if not a_publicar:
        print("No hay ofertas aprobadas sin publicar.")
        return

    for d in a_publicar:
        canal = canales.get(d.get("canal") or
                            ("nicho" if d.get("categoria") == "mascotas" else "general"))
        texto = texto_publicacion(d, afiliados)
        imagen = d.get("imagen")
        if not imagen:
            import finder
            imagen = finder.imagen_og(d["url"])
            if imagen:
                d["imagen"] = imagen
        if args.simular:
            print(f"\n--- iría a {canal or '(sin canal configurado)'} ---")
            print(texto)
            continue
        if not canal:
            print(f"⚠️ sin canal para {d['categoria']}: {d['titulo'][:50]}")
            continue
        ok, r = publicar_en(token, canal, texto, imagen)
        if ok:
            d["publicada"] = True
            print(f"✅ publicado en {canal}: {d['titulo'][:50]}")
        else:
            print(f"❌ {canal}: {r.status_code} {r.text[:200]}")
        time.sleep(1.2)

    if not args.simular:
        PENDING.write_text(json.dumps(ofertas, ensure_ascii=False, indent=1),
                           encoding="utf-8")


if __name__ == "__main__":
    main()
