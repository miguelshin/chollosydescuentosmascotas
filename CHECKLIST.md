# ✅ Checklist — Chollos y Descuentos Mascotas

_Actualizado: 13/12/2026_

## Infraestructura

- [x] Bot de Telegram y chat privado configurados
- [x] Canal `@chollosyofertasmascotas` con el bot como admin
- [x] Rastreador: Amazon, MediaMarkt, PcComponentes, Tiendanimal, Kiwoko, AliExpress
- [x] Verificación de precios antes de publicar/enviar
- [x] Blog estático en `docs/` publicado con GitHub Pages
- [x] Subida automática al repo (`push_git.py`)
- [x] Workflow de GitHub Actions (búsqueda, blog, avisos, 6 publicaciones/día)
- [x] Detección de promos condicionales (2ª unidad, packs) y de códigos de descarga (se publican indicándolo)
- [x] Repo limpio (scripts de prueba en `_archivo/` local)

## Pendiente

- [ ] **Secreto `CONFIG_YAML`** en GitHub (sin él el workflow falla)
- [ ] Primera ejecución de Actions y comparar rendimiento con el PC
- [ ] Solicitar programas en Awin: PcComponentes, Fnac, Leroy Merlin
- [ ] Tradedoubler: esperar aprobación de Kiwoko y Tiendanimal
- [ ] Amazon: 3 ventas en 180 días (nunca comprar uno mismo)
- [ ] Difusión del canal (tráfico)
- [ ] Dogfy Diet: pedir aprobación de contenido
- [ ] Opcional: Gmail para borradores por correo
- [ ] Opcional: canal general

## Chollometro

- [x] Borradores por Telegram (título, precios, enlace, descripción)
- [x] Comprobación de duplicados por título + precio + antigüedad
- [x] Formato cupón para promos de 2ª unidad
- [ ] Publicar 1-2 al día desde el móvil (manual)
- [ ] Descartado: automatizar con navegador (bloqueo por IP/sesión)
