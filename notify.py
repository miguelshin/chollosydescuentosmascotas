# -*- coding: utf-8 -*-
"""
Avisos por Telegram de las ofertas pendientes.

Uso:
    python notify.py               # envía las pendientes y las marca como avisadas
    python notify.py --limit 5     # solo las 5 mejores
    python notify.py --test        # mensaje de prueba para comprobar el bot
"""
import argparse
import json
import sys
import time
from pathlib import Path

import requests
import yaml

BASE = Path(__file__).parent
DATA = BASE / "data"
PENDING = DATA / "pending.json"
API = "https://api.telegram.org/bot{token}/{metodo}"


def cargar_config():
    cfg = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
    tg = cfg.get("telegram") or {}
    token = (tg.get("bot_token") or "").strip()
    chat = str(tg.get("chat_id") or "").strip()
    if not token or "PEGA_AQUI" in token:
        sys.exit("❌ Falta el token del bot en config.yaml (telegram.bot_token).\n"
                 "   Créalo con @BotFather y pégalo ahí.")
    if not chat or "PEGA_AQUI" in chat:
        sys.exit("❌ Falta tu chat_id en config.yaml (telegram.chat_id).\n"
                 "   Escríbele 'hola' a tu bot y mira https://api.telegram.org/bot<TOKEN>/getUpdates")
    return token, chat, (cfg.get("afiliados") or {})


def enviar(token, chat, texto, preview=False, imagen=None):
    """Envía un mensaje; si hay imagen, la manda como foto con pie de foto.
    Nunca lanza excepción: devuelve True/False."""
    if imagen:
        try:
            r = requests.post(
                API.format(token=token, metodo="sendPhoto"),
                json={"chat_id": chat, "photo": imagen, "caption": texto,
                      "parse_mode": "HTML"},
                timeout=25,
            )
            if r.status_code == 200:
                return True
            print(f"⚠️ foto rechazada ({r.status_code}), se envía texto")
        except requests.RequestException as e:
            print(f"⚠️ foto: {type(e).__name__}, se envía texto")

    try:
        r = requests.post(
            API.format(token=token, metodo="sendMessage"),
            json={"chat_id": chat, "text": texto, "parse_mode": "HTML",
                  "disable_web_page_preview": not preview},
            timeout=20,
        )
    except requests.RequestException as e:
        print(f"❌ texto: {type(e).__name__}")
        return False

    if r.status_code != 200:
        print("❌ Telegram:", r.status_code, r.text[:200])
        return False
    return True


def formatear(d, afiliados=None):
    """Una oferta -> bloque de texto para Telegram."""
    import afiliados as af
    titulo = d["titulo"].replace("<", "&lt;").replace(">", "&gt;")
    if len(titulo) > 110:
        titulo = titulo[:107] + "..."
    dto = d.get("descuento")
    cabecera = f"<b>{dto}% dto</b> · " if dto else ""
    url = af.con_afiliado(d, afiliados or {})
    lineas = [
        f"{cabecera}{titulo}",
        f"💶 <b>{d['precio']:.2f} €</b>"
        + (f" <s>{d['precio_anterior']:.2f} €</s>" if d.get("precio_anterior") else "")
        + f" · {d['tienda'].capitalize()}",
        f'🔗 <a href="{url}">Ver oferta</a>',
    ]
    return "\n".join(lineas)


def partir(mensajes, limite=3800):
    """Une bloques en mensajes que no superen el límite de Telegram."""
    trozos, actual = [], []
    largo = 0
    for m in mensajes:
        if largo + len(m) + 2 > limite and actual:
            trozos.append("\n\n".join(actual))
            actual, largo = [], 0
        actual.append(m)
        largo += len(m) + 2
    if actual:
        trozos.append("\n\n".join(actual))
    return trozos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--todas", action="store_true",
                    help="reenviar también las ya avisadas")
    args = ap.parse_args()

    token, chat, afiliados = cargar_config()

    if args.test:
        ok = enviar(token, chat, "✅ <b>Bot conectado</b>\nLos avisos de chollos "
                                 "llegarán por aquí.")
        sys.exit(0 if ok else 1)

    pendientes = []
    if PENDING.exists():
        pendientes = json.loads(PENDING.read_text(encoding="utf-8"))

    if not args.todas:
        pendientes = [d for d in pendientes if not d.get("avisada")]

    # mejores primero: descuento, luego precio bajo
    pendientes.sort(key=lambda d: (-(d.get("descuento") or 0), d.get("precio") or 0))
    if args.limit:
        pendientes = pendientes[:args.limit]

    if not pendientes:
        print("No hay ofertas nuevas que avisar.")
        return

    por_categoria = {}
    for d in pendientes:
        por_categoria.setdefault(d.get("categoria") or "otros", []).append(d)

    enviadas = []
    for cat, lista in por_categoria.items():
        enviar(token, chat,
               f"🔥 <b>{len(lista)} chollo(s) de {cat}</b>", preview=True)
        for d in lista:
            try:
                ok = enviar(token, chat, formatear(d, afiliados), imagen=d.get("imagen"))
            except Exception as e:
                print(f"⚠️ fallo con una oferta: {type(e).__name__}")
                ok = False
            if ok:
                enviadas.append(d["id"])
            time.sleep(0.6)  # cortesía con el límite de Telegram
        print(f"✅ {cat}: {len(lista)} ofertas avisadas")

    # marcar como avisadas
    if PENDING.exists() and enviadas:
        ids = set(enviadas)
        todos = json.loads(PENDING.read_text(encoding="utf-8"))
        for d in todos:
            if d["id"] in ids:
                d["avisada"] = True
        PENDING.write_text(json.dumps(todos, ensure_ascii=False, indent=1),
                           encoding="utf-8")


if __name__ == "__main__":
    main()
