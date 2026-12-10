# 📤 Cómo publicar el blog (y tener URL válida para Amazon y Awin)

El blog se genera solo en la carpeta `site/`. Cada vez que ejecutes
`python finder.py` puedes regenerarlo con:

```powershell
python sitio.py
```

## Antes de publicar: rellena tus datos

Edita `sitio.py` (5 líneas al principio):

```python
BASE_URL = "https://TUUSUARIO.github.io/chollos"   # la URL final
EMAIL    = "TU-CORREO@ejemplo.com"                  # obligatorio para Amazon
```

**Amazon exige una dirección de contacto visible**: sin ella, rechazan el sitio.

## Opción A — GitHub Pages (gratis, recomendado)

1. Crea cuenta en github.com
2. Crea un repositorio público llamado `chollos`
3. Sube el contenido de la carpeta `site/` (no la carpeta, su contenido):
   - En la web de GitHub: *Add file → Upload files* → arrastra todo
4. Ve a *Settings → Pages* → Source: **Deploy from a branch** → Branch `main` / `/root`
5. Espera 1-2 minutos: tu URL será `https://TUUSUARIO.github.io/chollos/`

Ventaja: es la URL que mejor aceptan Amazon y Awin, y es gratis para siempre.

## Opción B — Netlify Drop (30 segundos, sin repositorio)

1. Entra en **app.netlify.com/drop**
2. Arrastra la carpeta `site` a la ventana
3. Te da una URL tipo `https://nombre-aleatorio.netlify.app`
4. Puedes cambiar el nombre en *Site settings → Change site name*

Ventaja: rapíssimo. Inconveniente: para actualizar hay que volver a arrastrar.

## Opción C — Cloudflare Pages

Similar a Netlify, con más tráfico gratis y dominio propio.

## Cuándo actualizar el blog

- Tras cada búsqueda (`python finder.py` + `python sitio.py`)
- En GitHub: vuelve a subir la carpeta `site` (o usa GitHub Desktop)
- En Netlify: arrastra de nuevo la carpeta

Los artículos antiguos quedan en el blog como histórico, lo que ayuda al SEO.

## Checklist antes de enviar la URL a Amazon

- [ ] `EMAIL` cambiado por uno real
- [ ] `BASE_URL` con la URL definitiva
- [ ] Al menos 15-20 ofertas visibles
- [ ] Páginas "Acerca de", "Contacto", "Privacidad" y "Aviso de afiliados" accesibles
- [ ] Un enlace al canal de Telegram
- [ ] El sitio carga sin errores en el móvil
