# -*- coding: utf-8 -*-
"""
Envía borradores de Chollometro a tu chat privado de Telegram.

Verifica el precio actual antes de enviar: si ha subido, no lo manda.

Uso:
    python enviar_chollometro.py                 # 3 borradores nuevos
    python enviar_chollometro.py --n 5 --verificar
    python enviar_chollometro.py --reiniciar --n 5 --verificar   # reenvía todo
"""
import argparse
import json
import re
import time
from pathlib import Path

import requests
import yaml

import chollometro
import finder

BASE = Path(__file__).parent
PENDING = BASE / "data" / "pending.json"
API = "https://api.telegram.org/bot{token}/sendMessage"


def limpia_titulo(t):
    return chollometro.limpiar(t).lower()[:60]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--verificar", action="store_true",
                    help="comprueba el precio real antes de enviar")
    ap.add_argument("--reiniciar", action="store_true",
                    help="vuelve a enviar también los ya enviados")
    args = ap.parse_args()

    cfg = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
    token = cfg["telegram"]["bot_token"].strip()
    chat = str(cfg["telegram"]["chat_id"]).strip()

    ofertas = json.loads(PENDING.read_text(encoding="utf-8"))

    if args.reiniciar:
        for d in ofertas:
            d.pop("chollometro", None)

    import unicodedata

    def firma(t):
        s = unicodedata.normalize("NFD", (t or "").lower())
        s = "".join(c for c in s if unicodedata.category(c) != "Mn")
        return " ".join(w for w in s.split() if len(w) > 2)[:45]

    ya_enviadas = {firma(d["titulo"]) for d in ofertas if d.get("chollometro")}

    cand = [d for d in ofertas
            if d.get("categoria") == "mascotas"
            and not d.get("chollometro")
            and d.get("tienda") in chollometro.TIENDAS
            and d.get("estado") != "caducada"
            and ((d.get("descuento") and d.get("precio_anterior"))
                 or re.search(r"(\d{1,2})\s*%\s*en la 2",
                              (d.get("promo") or "").lower()))]

    # las promos de 2ª unidad se envían como oferta con su % equivalente
    for d in cand:
        if d.get("descuento") or not d.get("promo"):
            continue
        m = re.search(r"(\d{1,2})\s*%\s*en la 2", d["promo"].lower())
        if not m:
            continue
        pct = int(m.group(1))
        d["descuento"] = pct
        d["precio_anterior"] = round(d["precio"] / (1 - pct / 100), 2)
        d["promo_cond"] = True
    def puntuacion(d):
        if d.get("descuento"):
            return d["descuento"]
        m = re.search(r"(\d{1,2})\s*%", d.get("promo") or "")
        return int(m.group(1)) if m else 0

    cand.sort(key=lambda d: (-puntuacion(d), d.get("precio") or 0))

    # sin duplicados del mismo producto
    vistos, unicos = set(ya_enviadas), []
    for d in cand:
        clave = firma(d["titulo"])
        if clave in vistos:
            continue
        vistos.add(clave)
        unicos.append(d)

    enviadas, descartadas = [], []
    for d in unicos:
        if len(enviadas) >= args.n:
            break

        # verificación de precio en vivo
        if args.verificar:
            precio, _ = finder.precio_actual(d["url"])
            if not precio:
                # no se puede comprobar (bloqueo): se envía con aviso
                d["precio_no_verificado"] = True
                print(f"  ?  {d['titulo'][:45]} (sin verificar, se envía igual)")
            elif precio > d["precio"] * 1.02:
                d["estado"] = "caducada"
                descartadas.append(d["titulo"][:45])
                print(f"  ✗  {d['titulo'][:45]}: subió a {precio:.2f} €")
                continue
            elif precio < d["precio"] * 0.98:
                print(f"  ↓  {d['titulo'][:45]}: bajó a {precio:.2f} €")
                d["precio"] = precio
                if d.get("precio_anterior"):
                    d["descuento"] = round((1 - precio / d["precio_anterior"]) * 100)

        actual = chollometro.eur(d["precio"])
        habitual = chollometro.eur(d["precio_anterior"])
        descuento = d.get("descuento")
        texto = ("📋 CHOLLOMETRO — campos listos para pegar\n\n"
                 f"TÍTULO ({len(chollometro.titulo_chollo(d))}/140):\n"
                 f"{chollometro.titulo_chollo(d)}\n\n")
        if not d.get("promo_cond"):
            texto += (f"PRECIO ACTUAL:\n{actual}\n\n"
                      f"PRECIO HABITUAL:\n{habitual}  (−{descuento}%)\n\n")
        if d.get("cupon"):
            texto += f"CÓDIGO DESCUENTO:\n{d['cupon']}\n\n"
        if d.get("precio_no_verificado"):
            texto += ("⚠️ No he podido comprobar el precio ahora mismo "
                      "(la tienda bloquea la consulta). Revísalo antes de publicar.\n\n")
        if d.get("promo_cond"):
            texto += ("ℹ️ Ese porcentaje se aplica en la 2.ª unidad "
                      "(por eso el precio habitual es el de una unidad).\n\n")
        texto += (
            f"ENLACE:\n{chollometro.url_limpia(d['url'])}\n\n"
            f"DESCRIPCIÓN:\n{chollometro.descripcion(d)}\n\n"
            "DISPONIBILIDAD: Online · Toda España"
        )
        try:
            r = requests.post(API.format(token=token), timeout=25, json={
                "chat_id": chat,
                "text": texto,
                "disable_web_page_preview": True,
            })
        except requests.RequestException as e:
            print(f"⚠️ {type(e).__name__} al enviar; sigo con la siguiente")
            continue
        if r.status_code == 200:
            d["chollometro"] = True
            enviadas.append(d["id"])
            print(f"✅ {chollometro.titulo_chollo(d)[:65]}")
        else:
            print(f"❌ {r.status_code} {r.text[:120]}")
        time.sleep(1)

    PENDING.write_text(json.dumps(ofertas, ensure_ascii=False, indent=1),
                       encoding="utf-8")
    print(f"\nEnviados {len(enviadas)} borradores"
          + (f" · descartados {len(descartadas)} por precio" if descartadas else ""))


if __name__ == "__main__":
    main()
