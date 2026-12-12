# -*- coding: utf-8 -*-
"""Diagnóstico del token de GitHub: ¿puede leer y escribir en el repo?"""
import base64
from pathlib import Path

import requests
import yaml

cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
gh = cfg["github"]
h = {"Authorization": f"Bearer {gh['token']}",
     "Accept": "application/vnd.github+json",
     "User-Agent": "chollos-diagnostico"}

owner, repo = gh["owner"], gh["repo"]

print("1) Identidad del token")
r = requests.get("https://api.github.com/user", headers=h, timeout=20)
print("   ", r.status_code, r.json().get("login", r.text[:100]) if r.status_code == 200 else r.text[:150])

print("\n2) Acceso al repositorio")
r = requests.get(f"https://api.github.com/repos/{owner}/{repo}", headers=h, timeout=20)
if r.status_code == 200:
    j = r.json()
    print("   OK ·", j["full_name"], "| privado:", j["private"])
else:
    print("   FALLO", r.status_code, r.text[:150])

print("\n3) Permiso de escritura (crear archivo de prueba)")
url = f"https://api.github.com/repos/{owner}/{repo}/contents/_diagnostico.txt"
body = {"message": "diagnostico", "content": base64.b64encode(b"ok").decode()}
r = requests.put(url, headers=h, json=body, timeout=20)
if r.status_code in (200, 201):
    print("   ✅ ESCRITURA OK")
    # borrar el archivo de prueba
    sha = r.json()["content"]["sha"]
    requests.delete(url, headers=h, json={"message": "limpieza", "sha": sha}, timeout=20)
    print("   (archivo de prueba eliminado)")
else:
    print("   ❌ SIN ESCRITURA:", r.status_code, r.text[:200])
    print("\n   Revisa en el token:")
    print("     - Repository access: Only select repositories ->", repo)
    print("     - Permissions -> Contents: Read and write")
