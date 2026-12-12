# ✅ Checklist del proyecto — Chollos y Descuentos Mascotas

_Actualizado: 10/12/2026_

## 1. Infraestructura (hecho por mí)

- [x] Bot de Telegram creado (`@chollos_mascotas_bot`)
- [x] Chat privado configurado para avisos (`chat_id 123993177`)
- [x] Canal de mascotas creado (`@chollosyofertasmascotas`)
- [x] Bot añadido como administrador del canal (puede publicar)
- [x] Rastreador funcionando: Amazon, MediaMarkt, PcComponentes, Tiendanimal, Kiwoko
- [x] Imágenes en las publicaciones
- [x] Plantilla con gancho (❌/✅, ahorro, hashtags)
- [x] Base de datos local (historial de precios, cupones, publicaciones)
- [x] Cupones automáticos por tienda
- [x] Publicaciones: **16** en el canal
- [x] Programación: búsqueda 08:30 + 6 publicaciones/día
- [x] Generador de enlaces de afiliado (Awin, Tradedoubler, Amazon)
- [x] Blog estático generado (`python sitio.py`): 29 ofertas de mascotas, páginas
      individuales, legales, sitemap y logo SVG
- [x] Blog **publicado en GitHub Pages**:
      https://miguelshin.github.io/chollosydescuentosmascotas/
- [x] Subida automática del blog a GitHub (token clásico configurado)
- [x] Verificado en producción: 38/38 páginas de Amazon con el tag de afiliado

## 2. Cuentas y programas de afiliación (tu parte)

| Red | Estado | Nota |
|---|---|---|
| Awin — cuenta | 🟡 Re-solicitada (10/12) | Antes había pocas publicaciones |
| Awin — ID publisher | ✅ `3182921` | Verificado, el tracking funciona |
| Awin — programas | ⬜ Pendiente | Solicitar: PcComponentes, Fnac, Leroy Merlin, Medpets |
| Tradedoubler — cuenta | 🔴 Rechazada | Reaplicar con más contenido |
| Tradedoubler — ID | ⬜ Pendiente | Necesario para Kiwoko y Tiendanimal |
| Amazon Asociados | 🟢 Tag `chollosydes08-21` configurado | Falta aprobación de la cuenta para comisionar |
| Chollometro | ✅ Cuenta creada | Publicar ofertas para sumar recompensas |

## 3. Canal de Telegram

- [x] Canal de mascotas
- [ ] Foto de perfil
- [ ] Descripción del canal
- [ ] Mensaje fijado de bienvenida
- [ ] Canal general (ofertas no-mascotas)
- [ ] Difusión para conseguir los primeros suscriptores

## 4. Mejoras pendientes (mi parte)

- [x] Historial de precios → detectar mínimo histórico
- [ ] Rascar cupones de las páginas de promociones (parcial)
- [ ] Capa de IA para redactar/puntuar (necesita clave de Gemini)
- [ ] Publicación en Chollometro (login con navegador)
- [ ] Publicación en X/Twitter (API de pago)

## 5. Datos que necesito de ti

1. **Email de contacto** para el blog (obligatorio para Amazon)
2. **Dónde publicar el blog**: GitHub Pages, Netlify... para fijar `BASE_URL`
3. ID de publisher de **Tradedoubler** (cuando te acepten)
2. Tag de **Amazon** (cuando te aprueben)
3. `@usuario` del **canal general** (si lo creas)
4. Códigos de **cupones** que veas (`python db.py cupon kiwoko CODIGO`)
5. Clave de **Gemini** (opcional, para la IA)
