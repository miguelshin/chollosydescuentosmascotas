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

    cand = [d for d in ofertas
            if d.get("categoria") == "mascotas"
            and not d.get("chollometro")
            and not d.get("publicada")
            and d.get("estado") != "caducada"
            and (d.get("promo") or (d.get("descuento") and d.get("precio_anterior")))]
    # promos primero (cupones), luego ofertas con precio real
    cand.sort(key=lambda d: (0 if d.get("promo") else 1,
                             -(d.get("descuento") or 0)))

    for d in cand[:5]:
        # comprobar duplicado en Chollometro
        r = puente.enviar("buscar_chollo", q=" ".join(d["titulo"].split()[:4]))
        titulos = [x.get("t", "") for x in (r.get("data") or [])] if r.get("ok") else []
        palabras = [w for w in d["titulo"].lower().split() if len(w) > 3][:2]
        if any(all(p in t.lower() for p in palabras) for t in titulos):
            print(f"ya existe: {d['titulo'][:50]}")
            continue

        # tipo: cupón si es promo, oferta si hay precio anterior
        tipo = "cupon" if d.get("promo") else "oferta"
        guardar = {"id": d["id"], "tipo": tipo, "titulo": d["titulo"],
                   "precio": d["precio"], "precio_anterior": d.get("precio_anterior"),
                   "promo": d.get("promo"), "tienda": d["tienda"], "url": d["url"]}
        PROPUESTA.write_text(json.dumps(guardar, ensure_ascii=False, indent=1),
                             encoding="utf-8")

        texto = ("¿Publicamos esta en Chollometro?\n\n" + texto_oferta(d)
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
        return

    print("No hay ofertas nuevas que proponer.")


if __name__ == "__main__":
    main()
