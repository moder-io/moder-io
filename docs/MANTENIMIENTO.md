# Mantenimiento del perfil

## Fuentes de contenido

- Edita `README.md` para cambiar la presentación o el stack del perfil. Las tarjetas de estadísticas proceden de GPRM y la actualización del portfolio no reescribe el README.
- Edita `data/profile.json` para ajustar selección, paleta, categorías y fichas. El portfolio comparte esa configuración.
- `data/snapshot.json` guarda una instantánea del catálogo público. El catálogo incorpora nuevos repositorios públicos propios y usa fichas personalizadas para los proyectos definidos en la configuración.
- `site/` contiene el estilo, los filtros, el icono y la vista previa social. Si cambia el branding, actualiza también `site/social.png`.

La identidad combina una malla tenue, trazas de red y tipografía de sistema. Usa menta para acciones, azul para información secundaria y superficies de alto contraste para lectura. El texto y los enlaces principales están en HTML o Markdown. El portfolio incluye búsqueda, filtros, selector de tema, enlace para saltar al contenido y una vista compacta en móvil.

## Desarrollo y comprobaciones

Se necesita Python 3.10+ para generar el contenido y Node.js para comprobar la sintaxis de JavaScript. No hay paquetes que instalar para compilar ni ejecutar el sitio.

```sh
python3 scripts/refresh.py
python3 scripts/build.py --site dist
python3 scripts/validate.py --online
node --check site/site.js
python3 -m http.server 8000 --directory dist
```

El último comando sirve una vista local en `http://localhost:8000`. La URL canónica del sitio se configura en `data/profile.json`. Para crear un nuevo PNG social del portfolio a partir de su cabecera se puede usar ImageMagick.

```sh
magick -background none -density 112 assets/branding/banner-dark.svg \
  -resize 1200x630 -background '#0b111d' -gravity center \
  -extent 1200x630 -strip -colors 128 PNG8:site/social.png
```

## Actualización automática

1. **Validar el perfil** comprueba las salidas reproducibles, los SVG, los enlaces locales y la sintaxis de JavaScript en PRs y al actualizar `master`. Comprueba los enlaces externos los martes y viernes y al ejecutarse manualmente.
2. **Actualizar perfil y publicar portfolio** reconstruye el sitio en los cambios de `master`. Los martes y viernes a las 06:21 UTC consulta la API y publica si los datos cambiaron. Tiene ejecución manual desde `master`.
3. La consulta tiene paginación y reintentos para fallos temporales. Si una consulta falla, la instantánea publicada se conserva. Si otra actualización cambia `master` durante el proceso, el push falla sin reescribir el historial. Vuelve a ejecutar el workflow desde la nueva versión de `master`.
4. El trabajo de actualización usa el token de GitHub Actions y prepara un parche en un contexto de solo lectura. El trabajo que lo aplica tiene permiso de escritura de contenido. El despliegue usa permisos de Pages y OIDC. Las acciones externas se fijan a SHAs oficiales.

El gráfico usa eventos públicos REST de las últimas cuatro semanas UTC para los proyectos del catálogo y Study Hub. El API limita el historial a 30 días y 300 eventos y puede mostrar actividad con retraso. Los pushes se cuentan como eventos. Las descargas suman los contadores de archivos de la última release estable. La distribución de lenguajes se mide por bytes de GitHub en repositorios propios, excluyendo forks y el repositorio de perfil. El sitio funciona con la instantánea de compilación y no hace consultas a GitHub desde el navegador.

- [API REST de eventos de GitHub](https://docs.github.com/es/rest/activity/events)
- [Configuración de GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)

## Recuperación

El estado inicial del repositorio de perfil corresponde a `fc4c6eaa2048d934438607bbc76fa6413570d247`. Para recuperar cambios publicados mediante una PR, crea una rama desde `master` y revierte el commit de fusión con `git revert -m 1 SHA_DE_FUSION`. Si hubo actualizaciones automáticas posteriores, resuelve los conflictos conservando la versión que debas restaurar. Previsualiza el cambio y publícalo mediante otra PR. Si también quieres retirar el sitio, despublica Pages en los ajustes del repositorio.

## Iconos y tarjetas del perfil

Las insignias locales de `assets/stack/` utilizan formas de [Simple Icons 16.40.0](https://github.com/simple-icons/simple-icons/tree/16.40.0). Las de SSH, SMB y Cargo usan símbolos de terminal, carpeta y paquete creados para el perfil. React y React Native comparten el átomo de React. El icono de ESP32-S3 usa el distintivo de Espressif.

Atribuciones específicas de Simple Icons. [Rust](https://www.rust-lang.org/policies/media-guide) ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)), [JavaScript](https://github.com/voodootikigod/logo.js) ([MIT](https://opensource.org/license/mit)), [Git](https://git-scm.com/about/logos) ([CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)) y [Tauri](https://github.com/tauri-apps/tauri-docs/blob/b1cdfa9d7c6d0b17dae60a90266ddced40a7b384/static/img/tauri.svg) ([CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/)).

El resumen y la distribución de lenguajes proceden de [GPRM](https://gprm.itsvg.in/). La racha usa [GitHub Readme Streak Stats](https://github.com/DenverCoder1/github-readme-streak-stats) y los trofeos, un espejo documentado de [GitHub Profile Trophy](https://github.com/ryo-ma/github-profile-trophy). El gráfico semanal se genera localmente. Los logros de GitHub enlazan a la insignia pública de la cuenta.
