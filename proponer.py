# -*- coding: utf-8 -*-
"""
Propone una oferta por Telegram con botones para publicarla en Chollometro.

- Elige la mejor oferta de mascotas pendiente (cupón si es promo, oferta si hay
  precio anterior real)
- Comprueba duplicados en Chollometro antes de proponerla
- Envía el mensaje con botones: ✅ Publicar / ⏭ Otra / ❌ Descartar

Uso: python proponer.py
"""
import json
from pathlib import Path

import requests
import yaml

import puente

BASE = Path(__file__).parent
PENDING = BASE / "data" / "pending.json"
PROPUESTA = BASE / "data" / "propuesta.json"
ENVIADAS = BASE / "data" / "propuestas_enviadas.json"


def cargar_cfg():
    cfg = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
    tg = cfg["telegram"]
    return tg["bot_token"].strip(), str(tg["chat_id"]).strip()


def texto_oferta(d):
    extra = ""
    try:
        import db
        minimo, n = db.minimo(d["id"])
        if minimo and n >= 2:
            if d["precio"] <= minimo * 1.01:
                extra = f"\n📉 Mínimo histórico nuestro: {minimo:.2f} € ({n} registros)"
            else:
                extra = f"\n📊 Visto antes desde {minimo:.2f} € ({n} registros)"
    except Exception:
        pass

    if d.get("promo"):
        return (f"🎟️ Cupón: {d['promo']}\n{d['titulo'][:80]}\n"
                f"🏪 {d['tienda'].capitalize()}{extra}")
    return (f"🛒 Oferta: {d['precio']:.2f} €"
            + (f" (antes {d['precio_anterior']:.2f} €)" if d.get("precio_anterior") else "")
            + f"\n{d['titulo'][:80]}\n🏪 {d['tienda'].capitalize()}{extra}")


def main():
    token, chat = cargar_cfg()
    ofertas = json.loads(PENDING.read_text(encoding="utf-8"))
    ya = set(json.loads(ENVIADAS.read_text(encoding="utf-8"))) if ENVIADAS.exists() else set()
    cfg = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
    permitidas = (cfg.get("publicacion") or {}).get("tiendas_permitidas") or []

    cand = [d for d in ofertas
            if d.get("categoria") == "mascotas"
            and not d.get("chollometro")
            and not d.get("publicada")
            and d["id"] not in ya
            and (not permitidas or d.get("tienda") in permitidas)
            and d.get("estado") != "caducada"
            and 8 <= (d.get("precio") or 0) <= 200
            and ((d.get("descuento") or 0) >= 25
                 or any(x in (d.get("promo") or "").lower()
                        for x in ("50%", "40%", "30%", "2ª unidad", "regalo")))]
    # promos primero (cupones), luego ofertas con precio real
    cand.sort(key=lambda d: (0 if d.get("promo") else 1,
                             -(d.get("descuento") or 0)))

    for d in cand[:8]:
        # comparar con lo que ya hay en Chollometro
        r = puente.enviar("comparar_chollo",
                          q=" ".join(d["titulo"].split()[:4]),
                          precio=float(d["precio"]))
        info = r.get("data") or {}
        if not r.get("ok"):
            print("error consultando Chollometro, se omite")
            continue

        if info.get("existe") and not info.get("mas_barato"):
            print(f"ya existe y no somos más baratos: {d['titulo'][:45]}")
            continue

        nota = ""
        if info.get("existe") and info.get("mas_barato"):
            nota = (f"\n💡 Ya existe una oferta a {info.get('precio')} €; "
                    f"la nuestra es más barata.")

        tipo = "cupon" if d.get("promo") else "oferta"
        guardar = {"id": d["id"], "tipo": tipo, "titulo": d["titulo"],
                   "precio": d["precio"], "precio_anterior": d.get("precio_anterior"),
                   "promo": d.get("promo"), "tienda": d["tienda"], "url": d["url"]}
        PROPUESTA.write_text(json.dumps(guardar, ensure_ascii=False, indent=1),
                             encoding="utf-8")

        texto = ("¿Publicamos esta en Chollometro?\n\n" + texto_oferta(d) + nota
                 + f"\n\n🔗 Oferta original:\n{d['url']}"
                 + "\n\nAl pulsar Publicar comprobaré precio y duplicado otra vez.")
        kb = {"inline_keyboard": [[
            {"text": "✅ Publicar", "callback_data": f"pub:{d['id']}"},
            {"text": "⏭ Otra", "callback_data": "otra"},
            {"text": "❌ Descartar", "callback_data": f"skip:{d['id']}"},
        ]]}
        resp = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage", timeout=30,
            json={"chat_id": chat, "text": texto, "reply_markup": kb,
                  "disable_web_page_preview": True})
        print("propuesta enviada" if resp.status_code == 200 else resp.text[:120])

        try:
            enviadas = json.loads(ENVIADAS.read_text(encoding="utf-8")) if ENVIADAS.exists() else []
        except Exception:
            enviadas = []
        if d["id"] not in enviadas:
            enviadas.append(d["id"])
        ENVIADAS.write_text(json.dumps(enviadas), encoding="utf-8")
        return

    print("No hay ofertas nuevas que proponer.")


if __name__ == "__main__":
    main()
