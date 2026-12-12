# -*- coding: utf-8 -*-
"""Comprueba que el bot puede publicar en el canal configurado."""
import yaml
import requests
from pathlib import Path

cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
token = cfg["telegram"]["bot_token"].strip()
canal = cfg["telegram"]["canal_nicho"].strip()

r = requests.get(f"https://api.telegram.org/bot{token}/getChat",
                 params={"chat_id": canal}, timeout=15).json()
if not r.get("ok"):
    print("❌ No se puede acceder al canal:", r.get("description"))
    raise SystemExit(1)

c = r["result"]
print(f"✅ Canal: {c.get('title')} (@{c.get('username')}) id={c.get('id')}")

m = requests.get(f"https://api.telegram.org/bot{token}/getChatMember",
                 params={"chat_id": canal, "user_id": c.get("id")}, timeout=15).json()
# comprobar permisos del bot
me = requests.get(f"https://api.telegram.org/bot{token}/getMe", timeout=15).json()["result"]
p = requests.get(f"https://api.telegram.org/bot{token}/getChatMember",
                 params={"chat_id": canal, "user_id": me["id"]}, timeout=15).json()
if p.get("ok"):
    res = p["result"]
    print(f"   rol del bot: {res.get('status')}")
    print(f"   puede publicar: {res.get('can_post_messages', 'n/a')}")
else:
    print("   ⚠️ no se pudo comprobar el rol:", p.get("description"))
