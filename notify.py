# -*- coding: utf-8 -*-
"""
Aviso diario por Telegram: UN solo resumen con las mejores ofertas nuevas.

Uso:
    python notify.py            # resumen con las 8 mejores pendientes
    python notify.py --limit 5
    python notify.py --test
"""
import argparse
import json
import sys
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
        sys.exit("❌ Falta telegram.bot_token en config.yaml")
    if not chat or "PEGA_AQUI" in chat:
        sys.exit("❌ Falta telegram.chat_id en config.yaml")
    return token, chat, (cfg.get("afiliados") or {})


def enviar(token, chat, texto):
    try:
        r = requests.post(API.format(token=token, metodo="sendMessage"), timeout=25,
                          json={"chat_id": chat, "text": texto, "parse_mode": "HTML",
                                "disable_web_page_preview": True})
        if r.status_code != 200:
            print("❌ Telegram:", r.status_code, r.text[:200])
            return False
        return True
    except requests.RequestException as e:
        print(f"❌ red: {type(e).__name__}")
        return False


def linea(d, afiliados):
    import afiliados as af
    titulo = d["titulo"].replace("<", "&lt;").replace(">", "&gt;")
    if len(titulo) > 80:
        titulo = titulo[:77] + "..."
    url = af.con_afiliado(d, afiliados)

    precio = f"{d['precio']:.2f}".replace(".", ",")
    if d.get("descuento"):
        etiqueta = f"<b>-{d['descuento']}%</b>"
    elif d.get("promo"):
        etiqueta = f"<b>{d['promo']}</b>"
    else:
        etiqueta = ""

    extra = f" · {d['tienda'].capitalize()}" if d.get("tienda") else ""
    return (f'{etiqueta} <a href="{url}">{titulo}</a>\n'
            f"     {precio} €{extra}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=8)
    ap.add_argument("--test", action="store_true")
    args = ap.parse_args()

    token, chat, afiliados = cargar_config()

    if args.test:
        ok = enviar(token, chat, "✅ <b>Bot conectado</b>\nLos resúmenes diarios "
                                 "llegarán por aquí.")
        sys.exit(0 if ok else 1)

    if not PENDING.exists():
        print("sin ofertas")
        return

    pendientes = json.loads(PENDING.read_text(encoding="utf-8"))
    nuevas = [d for d in pendientes
              if not d.get("avisada") and d.get("estado") != "caducada"]
    nuevas.sort(key=lambda d: (-(d.get("descuento") or 0), d.get("precio") or 0))
    seleccion = nuevas[:args.limit]

    if not seleccion:
        print("No hay ofertas nuevas que avisar.")
        return

    cabecera = f"🛒 <b>{len(seleccion)} ofertas nuevas para mascotas</b>\n"
    bloques = [linea(d, afiliados) for d in seleccion]
    texto = cabecera + "\n\n" + "\n\n".join(bloques)
    texto += ("\n\n👉 Más en el canal: @chollosyofertasmascotas")

    if len(texto) > 3900:
        texto = texto[:3900] + "…"

    if not enviar(token, chat, texto):
        return

    ids = {d["id"] for d in seleccion}
    for d in pendientes:
        if d["id"] in ids:
            d["avisada"] = True
    PENDING.write_text(json.dumps(pendientes, ensure_ascii=False, indent=1),
                       encoding="utf-8")
    print(f"✅ resumen enviado con {len(seleccion)} ofertas")


if __name__ == "__main__":
    main()
