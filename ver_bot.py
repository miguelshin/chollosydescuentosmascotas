# -*- coding: utf-8 -*-
"""Comprueba el bot y busca tu chat_id en los mensajes recibidos."""
import sys

import requests
import yaml
from pathlib import Path

cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
token = (cfg["telegram"]["bot_token"] or "").strip()

# 1) ¿el bot es válido?
me = requests.get(f"https://api.telegram.org/bot{token}/getMe", timeout=15).json()
if not me.get("ok"):
    sys.exit(f"Token inválido: {me}")
bot_username = me["result"]["username"]
print(f"✅ Bot correcto: @{bot_username} ({me['result']['first_name']})")

# 2) ¿hay mensajes?
resp = requests.get(f"https://api.telegram.org/bot{token}/getUpdates", timeout=15).json()
updates = resp.get("result", [])
print(f"Mensajes recibidos: {len(updates)}")

chats = {}
for u in updates:
    msg = u.get("message") or u.get("edited_message") or u.get("channel_post") or {}
    chat = msg.get("chat") or {}
    if chat.get("id"):
        chats[chat["id"]] = f"{chat.get('type')} · {chat.get('first_name') or chat.get('title')}"

if not chats:
    print("\n⚠️ Todavía no le has escrito al bot.")
    print(f"   Abre Telegram, busca @{bot_username} y pulsa START / envía 'hola'.")
else:
    print("\nChats encontrados (copia el número):")
    for cid, desc in chats.items():
        print(f"   chat_id = {cid}   ({desc})")
