# -*- coding: utf-8 -*-
"""
Envía los borradores de Chollometro por correo (Gmail SMTP).

Requiere en config.yaml:
    correo:
      smtp: "smtp.gmail.com"
      puerto: 465
      usuario: "miguelaob@gmail.com"
      password: "xxxx xxxx xxxx xxxx"   # contraseña de aplicación de Google
      destino: "miguelaob@gmail.com"

Uso:
    python enviar_correo.py            # 3 borradores
    python enviar_correo.py --n 5
"""
import argparse
import json
import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path

import yaml

import chollometro

BASE = Path(__file__).parent
PENDING = BASE / "data" / "pending.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3)
    args = ap.parse_args()

    cfg = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
    c = cfg.get("correo") or {}
    if not c.get("usuario") or not c.get("password"):
        print("❌ Falta configurar 'correo' en config.yaml "
              "(usuario y contraseña de aplicación de Gmail).")
        return

    ofertas = json.loads(PENDING.read_text(encoding="utf-8"))
    cand = [d for d in ofertas
            if d.get("categoria") == "mascotas"
            and not d.get("chollometro")
            and d.get("tienda") in chollometro.TIENDAS]
    cand.sort(key=lambda d: (-(d.get("descuento") or 0), d.get("precio") or 0))

    vistos, unicos = set(), []
    for d in cand:
        clave = chollometro.limpiar(d["titulo"]).lower()[:60]
        if clave in vistos:
            continue
        vistos.add(clave)
        unicos.append(d)
    cand = unicos[:args.n]

    if not cand:
        print("No hay ofertas nuevas para Chollometro.")
        return

    lineas_html = []
    texto_plano = []
    for d in cand:
        titulo = chollometro.titulo_chollo(d)
        enlace = chollometro.url_limpia(d["url"])
        desc = chollometro.descripcion(d)
        precio = f"{chollometro.eur(d['precio'])} €"

        texto_plano.append(
            f"TÍTULO: {titulo}\nPRECIO: {precio}\nENLACE: {enlace}\n"
            f"DESCRIPCIÓN: {desc}\n" + "-" * 60)
        lineas_html.append(f"""
        <div style="border:1px solid #e2e8f0;border-radius:10px;padding:16px;margin:14px 0">
          <p style="margin:0 0 6px"><b>TÍTULO</b><br>{titulo}</p>
          <p style="margin:0 0 6px"><b>PRECIO</b><br>{precio}</p>
          <p style="margin:0 0 6px"><b>ENLACE</b><br>
            <a href="{enlace}">{enlace}</a></p>
          <p style="margin:0"><b>DESCRIPCIÓN</b><br>{desc}</p>
        </div>""")

    msg = EmailMessage()
    msg["Subject"] = f"Chollometro: {len(cand)} borradores listos ({chollometro.eur(cand[0]['precio'])} €)"
    msg["From"] = c["usuario"]
    msg["To"] = c.get("destino") or c["usuario"]
    msg.set_content(
        "Borradores para publicar en Chollometro (enlaces sin afiliado):\n\n"
        + "\n\n".join(texto_plano))
    msg.add_alternative(
        "<html><body style=\"font-family:system-ui,sans-serif;max-width:640px;margin:auto\">"
        "<h2>Borradores para Chollometro</h2>"
        "<p>Enlaces limpios (sin afiliado). Copia y pega en la web.</p>"
        + "".join(lineas_html) + "</body></html>",
        subtype="html")

    contexto = ssl.create_default_context()
    with smtplib.SMTP_SSL(c.get("smtp", "smtp.gmail.com"),
                          int(c.get("puerto", 465)), context=contexto) as s:
        s.login(c["usuario"], c["password"].replace(" ", ""))
        s.send_message(msg)

    for d in cand:
        d["chollometro"] = True
    PENDING.write_text(json.dumps(ofertas, ensure_ascii=False, indent=1),
                       encoding="utf-8")
    print(f"✅ Correo enviado con {len(cand)} borradores a {msg['To']}")


if __name__ == "__main__":
    main()
