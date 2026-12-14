# 📌 CONTEXTO DEL PROYECTO — Chollos y Descuentos Mascotas

_Actualizado: 13/12/2026_

Documento de arranque: léelo antes de tocar nada en una sesión nueva.

---

## 1. Qué es

Sistema que rastrea ofertas de productos para mascotas, las publica en un canal de
Telegram y en un blog, y genera enlaces de afiliado.

| Recurso | Enlace |
|---|---|
| Canal | `@chollosyofertasmascotas` (bot `@chollos_mascotas_bot`) |
| Blog | https://miguelshin.github.io/chollosydescuentosmascotas/ |
| Repo | `github.com/miguelshin/chollosydescuentosmascotas` (público) |
| Carpeta local | `C:\Users\Miguel\Documents\chollosydescuentosmascotas\chollos` |

---

## 2. Arquitectura actual

```
GitHub Actions (sin PC)
  07:30 España: finder → verificar_ofertas → sitio → notify → enviar_chollometro
  6 veces al día: publicar_diario --n 1  (canal de Telegram)
  commit automático de data/ y docs/

GitHub Pages
  sirve /docs (blog estático generado por sitio.py)

PC (opcional, solo para Chollometro)
  chollometro_worker.py + cmd.py + puente.py + bot_listener.py
```

- `config.yaml` **no se sube**: en Actions llega por el secreto `CONFIG_YAML`.
- Estado persistente en `data/` (pending.json, seen.json, chollos.db), versionado.

---

## 3. Scripts (los que quedan)

| Archivo | Función |
|---|---|
| `finder.py` | Rastreador: Amazon, MediaMarkt, PcComponentes, Tiendanimal, Kiwoko, AliExpress |
| `verificar_ofertas.py` | Revisa precios guardados; marca `caducada` si subieron |
| `notify.py` | Avisos privados por Telegram (una vez por oferta) |
| `plantilla.py` | Texto de las publicaciones del canal |
| `publicar_diario.py` | Publica N ofertas en el canal |
| `sitio.py` | Genera el blog en `docs/` |
| `chollometro.py` | Borradores de Chollometro (enlace limpio) |
| `revisar.py` | **Control obligatorio** de toda propuesta (duplicado + buena oferta) |
| `duplicados.py` | Lee Chollometro y detecta ofertas ya publicadas (precio y fecha) |
| `precioreal.py` | Histórico de precios: habitual 90 días, mínimo 2 años, días más baratos |
| `chollos_switch2.py` | Busca juegos/accesorios de Switch 2 con bajada real |
| `gaming.py` | Compara el mismo producto entre GAME, Miravia y PcComponentes |
| `detalles.py` | Extrae tipo, animal, formato y marca del título |
| `db.py` | SQLite: historial de precios, cupones, publicaciones |
| `afiliados.py` | Genera enlaces de afiliado (Awin, Tradedoubler, Amazon) |
| `browser.py` | Playwright para tiendas con anti-bot |
| `oferta_manual.py` | Añade ofertas a mano (Dogfy, promos) |
| `publicar.py` / `aprobar.py` | Publicación y revisión manual |
| `agregar_iskaypet.py` | Añade promos de Kiwoko/Tiendanimal con su texto correcto |
| `limpiar_promos.py` | Descarta etiquetas de marketing sin descuento real |
| `push_git.py` | Sube el proyecto al repo (git vía dulwich, sin instalar git) |
| `proponer.py` / `bot_listener.py` | Propuesta por Telegram con botones (solo PC) |
| `chollometro_worker.py` / `cmd.py` / `puente.py` | Control de Chrome para publicar (solo PC) |
| `verificar_repo.py` / `verificar_pages.py` | Diagnóstico del repo y de Pages |

Los scripts antiguos de pruebas están en `_archivo/` (no se suben).

---

## 4. Comandos

```powershell
cd C:\Users\Miguel\Documents\chollosydescuentosmascotas\chollos

python finder.py                     # buscar ofertas (~8 min)
python verificar_ofertas.py --n 25   # comprobar precios
python sitio.py                      # regenerar blog en docs/
python push_git.py                   # subir al repo
python notify.py                     # avisos a Telegram
python publicar_diario.py --n 1      # publicar en el canal
python enviar_chollometro.py --n 3 --verificar
python resumen_mascotas.py           # ver pendientes de mascotas
python db.py stats                   # estadísticas
python db.py cupon kiwoko CODIGO     # guardar cupón
python oferta_manual.py --tienda dogfydiet --titulo "..." --precio 30 --url "..."
python verificar_repo.py             # estado del repo
```

---

## 5. Afiliaciones

| Red | Estado | IDs |
|---|---|---|
| **Amazon** | Alta hecha; revisión tras 3 ventas/180 días | `chollosydes08-21` |
| **Awin** | Cuenta creada | publisher `3182921` |
| Dogfy Diet | Solicitado (solo web) | `30121` (25 €/venta) |
| zooplus ES | Solicitado | `11122` |
| Petolo | Solicitado | `129273` |
| PcComponentes / Fnac / Leroy | Sin solicitar | `20982`, `77630`, `20598` |
| **Tradedoubler** | Solicitudes pendientes | site `3512836` |
| Kiwoko / Tiendanimal | Pendientes de aprobación | `231187`, `306110` |

`tradedoubler_activo: false` → mientras no aprueben, esas tiendas usan enlace directo.

### Reglas de enlaces

- **Canal**: afiliado; **Amazon pasa por el blog** (`amazon_via_blog: true`).
- **Blog**: afiliado.
- **Chollometro**: enlace limpio (sin afiliado).
- **Dogfy Diet**: `solo_web` (nunca al canal) y requiere aprobación de contenido.

---

## 6. Calidad de ofertas (aprendido a golpes)

- **Promos condicionales** (`-50% en 2ª ud`, `2x3`, pack): se guardan en `promo`,
  **nunca** como precio tachado. Van bien como **cupón** en Chollometro.
- **`anterior_estimado`**: precio anterior calculado desde el %, no fiable → no usar
  en Chollometro.
- **`precio_anterior_real`**: precio tachado de la tienda (Amazon) → válido.
- **Chollometro rechaza**:
  - Rebajas permanentes o "habituales" (el precio es el de siempre).
  - Cupones de un solo uso.
- **Códigos de descarga: SÍ se aceptan** si son de tienda oficial
  (Game Key Card, `Code in a box`). Hay ofertas activas con cientos de grados.
  Lo que no se acepta son cupones de un solo uso ni claves de tiendas no fiables.
  Al publicarlos, decirlo en el título y en la descripción (no es cartucho).
- **Duplicados (regla oficial)**: mismo enlace = mismo chollo.
  - Anterior con <1 mes: se queda la nueva solo si es >5% y >1 € más barata.
  - Anterior con >1 mes: se queda la nueva si el precio cambia.
  - Si la anterior estaba agotada: se queda la nueva.
- **Chollometro está saturado** en videojuegos; el nicho de mascotas funciona mejor.

---

## 7. Chollometro (manual, desde el móvil)

- `enviar_chollometro.py` manda 3 borradores/día al Telegram privado.
- Formato: TÍTULO, PRECIO ACTUAL, PRECIO HABITUAL, ENLACE, DESCRIPCIÓN.
- Reglas que pide la web: palabras propias, explicar por qué es buena oferta,
  no copiar-pegar, descripción ordenada.
- Automatización con navegador: **descartada** (login, anti-bot, IP, ToS). El worker
  sigue en el repo por si se retoma en local.

---

## 8. Pendientes

1. **Crear el secreto `CONFIG_YAML`** en GitHub → sin él, el workflow falla.
2. Comprobar la primera ejecución de Actions (puede encontrar menos ofertas que el PC).
3. Solicitar programas en **Awin** (PcComponentes, Fnac, Leroy) y esperar **Tradedoubler**.
4. Amazon: llegar a 3 ventas en 180 días. **Nunca comprar uno mismo.**
5. Difusión del canal (tráfico): grupos de mascotas, foros, Reddit.
6. Dogfy Diet: pedir aprobación de contenido a `affiliate@dogfydiet.com`.
7. Opcional: contraseña de aplicación de Gmail para borradores por correo.
8. Opcional: canal general para ofertas no-mascotas.

---

## 9. Seguridad

- `config.yaml` contiene tokens; **nunca** subirlo (está en `.gitignore` implícito por
  el script: solo se envían scripts, data, docs y .github).
- `push_git.py` no sube config.yaml ni perfiles de navegador.
- Si se comparten tokens por chat, regenerarlos al terminar.
