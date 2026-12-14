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
    """Borrador completo (título, precios si aplican, enlace y descripción)."""
    import chollometro as ch
    import re

    formato = d.get("formato") or ""
    nombre = ch.limpiar(d["titulo"])

    if d.get("promo"):
        pct = re.search(r"(\d{1,2})\s*%", d["promo"])
        pct = int(pct.group(1)) if pct else 20
        unidad = d["precio"]
        par = round(unidad + unidad * (1 - pct / 100), 2)
        antes = round(unidad * 2, 2)
        titulo = f"{nombre[:70]} {formato} - {pct}% en la 2ª unidad".replace("  ", " ")
        desc = (f"En {d['tienda'].capitalize()}, la segunda unidad está al {pct}%.\n\n"
                f"• Cuentas claras: la unidad sale a {ch.eur(unidad)} € y dos se "
                f"quedan en {ch.eur(par)} € frente a {ch.eur(antes)} €.\n"
                "• Hay que añadir dos unidades al carrito para que se aplique.\n"
                f"• Formato: {formato or 'el indicado en la ficha'}.\n\n"
                "Precio comprobado hoy y puede variar.")
        return (f"TÍTULO ({len(titulo)}/140):\n{titulo}\n\n"
                f"PRECIO ACTUAL (2 uds.):\n{ch.eur(par)}\n\n"
                f"PRECIO HABITUAL (2 uds.):\n{ch.eur(antes)}\n\n"
                f"ENLACE:\n{d['url']}\n\n"
                f"DESCRIPCIÓN:\n{desc}\n\n"
                f"ℹ️ Los precios son de 2 unidades (la 2ª al {pct}%).")

    titulo = ch.titulo_chollo(d)
    return (f"TÍTULO ({len(titulo)}/140):\n{titulo}\n\n"
            f"PRECIO ACTUAL:\n{ch.eur(d['precio'])}\n\n"
            f"PRECIO HABITUAL:\n{ch.eur(d.get('precio_anterior') or 0)}\n\n"
            f"ENLACE:\n{d['url']}\n\n"
            f"DESCRIPCIÓN:\n{ch.descripcion(d)}")


def main():
    token, chat = cargar_cfg()
    ofertas = json.loads(PENDING.read_text(encoding="utf-8"))
    ya = set(json.loads(ENVIADAS.read_text(encoding="utf-8"))) if ENVIADAS.exists() else set()
    cfg = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
    permitidas = (cfg.get("publicacion") or {}).get("tiendas_permitidas") or []

    cand = [d for d in ofertas
            if d.get("categoria") == "mascotas"
            and not d.get("chollometro")
            and not d.get("propuesta")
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
        # comparar con lo que ya hay en Chollometro (si el PC está disponible)
        r = puente.enviar("comparar_chollo",
                          q=" ".join(d["titulo"].split()[:4]),
                          precio=float(d["precio"]), espera=10)
        info = r.get("data") or {}
        if not r.get("ok"):
            info = {}   # sin PC: se propone igualmente, sin comparación

        # duplicado real: mismo enlace de tienda, o título+precio parecido y reciente
        if info.get("existe"):
            fecha = (info.get("fecha") or "").lower()
            vieja = bool(re.search(r"(hace\s+[3-9]\s+mes|hace\s+\d+\s+año|hace\s+1\s+año)", fecha))
            mismo = info.get("mismo_enlace")
            parecido = False
            try:
                p_exist = float(info.get("precio") or 0)
                parecido = p_exist and abs(p_exist - float(d["precio"])) <= max(0.6, float(d["precio"]) * 0.05)
            except Exception:
                pass
            if (mismo or parecido) and not vieja and not info.get("mas_barato"):
                print(f"ya existe ({'mismo enlace' if mismo else 'mismo precio'}): "
                      f"{d['titulo'][:45]}")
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
                 + "\n\n🖥️ Si tu PC está apagado, el botón no responderá: "
                   "copia el borrador y publícalo a mano."
                 + "\nAl pulsar Publicar comprobaré precio y duplicado otra vez.")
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

        # marcar en la bandeja (esto sí se sincroniza con GitHub)
        for o in ofertas:
            if o["id"] == d["id"]:
                o["propuesta"] = True
        PENDING.write_text(json.dumps(ofertas, ensure_ascii=False, indent=1),
                           encoding="utf-8")
        return

    print("No hay ofertas nuevas que proponer.")


if __name__ == "__main__":
    main()
