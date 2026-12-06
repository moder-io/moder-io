"""Render project pages and the searchable catalog without runtime API calls."""
from html import escape
import shutil
from urllib.parse import quote

from build import BASE, CONFIG, LOGIN, PROFILE, ROOT, chart_description, docs_url, project_url, release_url, write

DESCRIPTION = "Proyectos de moder-io sobre dispositivos conectados, servidores y escritorio Linux."
EVENTS = {
    "push": "Cambios en código", "release": "Publicación", "pull_request": "Pull request",
    "review": "Revisión", "issue": "Issue",
}


def layout(title, page, prefix, content, description=DESCRIPTION):
    css = ":root{" + "".join(
        f"--{key}:{value};" for key, value in CONFIG["palette"]["dark"].items()
    ) + '}[data-theme="light"]{' + "".join(
        f"--{key}:{value};" for key, value in CONFIG["palette"]["light"].items()
    ) + '}@media(prefers-color-scheme:light){:root:not([data-theme]){' + "".join(
        f"--{key}:{value};" for key, value in CONFIG["palette"]["light"].items()
    ) + "}}"
    return f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(description)}">
  <link rel="canonical" href="{BASE}{page}">
  <meta property="og:type" content="website">
  <meta property="og:locale" content="es_ES">
  <meta property="og:title" content="{escape(title)}">
  <meta property="og:description" content="{escape(description)}">
  <meta property="og:url" content="{BASE}{page}">
  <meta property="og:image" content="{BASE}social.png">
  <meta property="og:image:alt" content="moder-io · Dispositivos conectados. Herramientas prácticas.">
  <link rel="icon" href="{prefix}site-mark.svg" type="image/svg+xml">
  <style>{css}</style>
  <link rel="stylesheet" href="{prefix}style.css">
  <script src="{prefix}site.js" defer></script>
</head>
<body>
  <a class="skip" href="#contenido">Saltar al contenido</a>
  <header class="top wrap">
    <a class="brand" href="{prefix or './'}"><span aria-hidden="true">⌁</span> {LOGIN}</a>
    <nav aria-label="Navegación principal">
      <a href="{prefix}#proyectos">Proyectos</a>
      <a href="{prefix}#actividad">Actividad</a>
      <a href="{PROFILE}">GitHub</a>
      <button id="theme" type="button" aria-pressed="false" hidden>Tema claro</button>
    </nav>
  </header>
  <main id="contenido" class="wrap">{content}</main>
  <footer class="wrap"><a href="{PROFILE}">{LOGIN} en GitHub</a> <span>Datos públicos de GitHub</span></footer>
</body>
</html>
"""


def project_card(project, editorial):
    name = project["name"]
    title = editorial.get("label", name)
    category = editorial.get("category", "other")
    stack = editorial.get("stack") or ([project["language"]] if project["language"] else [])
    mark = editorial.get("mark", name[:2].upper())
    summary = editorial.get("summary") or project["description"] or ""
    version = project["release"]["tag"] if project["release"] else ""
    if project["archived"]:
        version = "Archivado"
    elif project["fork"]:
        version = "Fork"
    tags = "".join(f"<li>{escape(tech)}</li>" for tech in stack)
    search = " ".join((title, summary, category, *stack))
    return f"""<li class="project" data-category="{escape(category)}" data-search="{escape(search)}"
                   data-stack="{escape('|'.join(stack))}">
  <div class="project-top"><span class="mark" aria-hidden="true">{escape(mark)}</span>
    <span class="version">{escape(version)}</span></div>
  <h3><a href="proyectos/{quote(name, safe='')}/">{escape(title)}</a></h3>
  <p>{escape(summary)}</p>
  <ul class="tags">{tags}</ul>
</li>"""


def relation(projects):
    names = {project["name"] for project, _ in projects}
    if not set(CONFIG["listen"]) <= names:
        return ""
    return """<div class="relation">
  <h3>Un mismo flujo de trabajo en móvil y escritorio</h3>
  <div class="network">
    <a href="proyectos/nexo/">Nexo <small>Android</small></a>
    <span>SSH · SMB · Pi-hole · WireGuard</span>
    <a href="proyectos/nexo-pc/">Nexo PC <small>Fedora</small></a>
  </div>
</div>"""


def overview(snapshot, projects):
    cards = "\n".join(project_card(*entry) for entry in projects)
    options = "".join(f'<option value="{key}">{escape(value)}</option>' for key, value in CONFIG["topics"].items()
                      if any(editorial.get("category", "other") == key for _, editorial in projects))
    techs = sorted({tech for item, editorial in projects for tech in (
        editorial.get("stack") or ([item["language"]] if item["language"] else [])
    )}, key=str.casefold)
    stack_options = "".join(f"<option>{escape(tech)}</option>" for tech in techs)
    items = "".join(
        f'<li><time datetime="{row["date"]}">{row["date"][8:10]}/{row["date"][5:7]}</time>'
        f'<span>{EVENTS[row["kind"]]} · {row["count"]}</span>'
        f'<a href="https://github.com/{row["repo"]}">{row["repo"]}</a></li>'
        for row in snapshot["activity"]
    )
    activity_list = f'<ul class="activity-list">{items}</ul>' if items else "<p>No hay eventos recientes disponibles.</p>"
    size = sum(snapshot["languages"].values())
    languages = "".join(
        f'<li><span>{escape(language)}</span><meter min="0" max="{size}" value="{count}" '
        f'aria-label="{escape(language)}"></meter><span>{count / size:.1%}</span></li>'
        for language, count in list(snapshot["languages"].items())[:6]
    )
    graph_alt = escape(chart_description(snapshot["weeks"]))
    graph = (
        '<img class="chart-dark" src="metrics/activity-dark.svg" width="720" height="194" '
        f'alt="{graph_alt}" loading="lazy">'
        '<img class="chart-light" src="metrics/activity-light.svg" width="720" height="194" '
        f'alt="{graph_alt}" loading="lazy">'
    )
    return f"""
<section class="hero" aria-labelledby="portada">
  <div>
    <h1 id="portada">Del dispositivo<br>al escritorio<span>.</span></h1>
    <p>Construyo prototipos conectados y herramientas para gestionar servidores y equipos Linux.</p>
    <a class="button" href="#proyectos">Explorar proyectos <span aria-hidden="true">↘</span></a>
  </div>
  <div class="hero-art" aria-hidden="true">
    <svg viewBox="0 0 400 320" fill="none">
      <path d="M66 70h58l74 90h91m-223 90h58l74-90m91 0 46-65m-46 65 46 65" stroke="currentColor" stroke-width="2"/>
      <circle cx="198" cy="160" r="44" stroke="currentColor" opacity=".22"/>
      <circle cx="198" cy="160" r="32" stroke="currentColor" opacity=".4"/>
      <g stroke="currentColor" stroke-width="2">
        <circle cx="66" cy="70" r="12"/><circle cx="66" cy="250" r="12"/>
        <circle cx="198" cy="160" r="15"/><circle cx="289" cy="160" r="10"/>
        <circle cx="335" cy="95" r="7"/><circle cx="335" cy="225" r="7"/>
      </g>
    </svg>
  </div>
</section>
<section id="proyectos" aria-labelledby="titulo-proyectos">
  <div class="section-head"><h2 id="titulo-proyectos">Proyectos</h2>
    <span id="results" role="status">{len(projects)} proyectos</span></div>
  <div id="filters" class="filters" hidden>
    <label>Buscar<input id="search" type="search" placeholder="Proyecto o tecnología"></label>
    <label>Categoría<select id="category"><option value="">Todas</option>{options}</select></label>
    <label>Tecnología<select id="technology"><option value="">Todas</option>{stack_options}</select></label>
  </div>
  <ul class="projects">{cards}</ul>
  <p id="no-results" hidden>No hay proyectos con esos filtros.</p>
  {relation(projects)}
</section>
<div class="bento">
  <section class="pane" aria-labelledby="sobre-mi"><h2 id="sobre-mi">Cómo trabajo</h2>
    <p>Defino qué debe hacer la primera versión, construyo lo necesario para probarla y simplifico lo que sobra. Me importan los detalles que ayudan a entender y usar una herramienta.</p>
  </section>
  <section class="pane" aria-labelledby="colaboracion"><h2 id="colaboracion">Colaboración</h2>
    <h3><a href="https://github.com/moder-endu/Study-Hub">Study Hub</a></h3>
    <p>Contribuí al empaquetado multiplataforma de este gestor de tareas de estudio para Android, Windows y Linux.</p>
    <a href="https://github.com/moder-endu/Study-Hub/pull/3">Ver aportación al proceso de compilación</a>
  </section>
</div>
<section id="actividad" aria-labelledby="titulo-actividad">
  <div class="section-head"><h2 id="titulo-actividad">Actividad en GitHub</h2>
    <a href="{PROFILE}#js-contribution-activity">Historial público</a></div>
  <div class="bento activity">
    <div class="pane">
      <h3>Últimos eventos públicos</h3>
      {graph}
      {activity_list}
    </div>
    <div class="pane">
      <h3>Lenguajes en los repositorios</h3>
      <p>Distribución por bytes según GitHub. Excluye forks y el repositorio de perfil.</p>
      <ul class="languages">{languages}</ul>
    </div>
  </div>
</section>
"""


def detail(project, editorial):
    name = editorial.get("label", project["name"])
    summary = editorial.get("summary") or project["description"] or ""
    details = escape(editorial.get("detail", ""))
    flow = editorial.get("flow", [])
    diagram = "".join(f"<li>{escape(label)}</li>" for label in flow)
    flow_panel = f'<section class="pane"><h2>Arquitectura</h2><ol class="flow">{diagram}</ol></section>' if diagram else ""
    release = project["release"]
    release_panel = ""
    if release:
        release_panel = (
            f'<section class="pane"><h2>Última versión estable</h2>'
            f'<p><a href="{release_url(project)}">{escape(release["tag"])}</a> · '
            f'<time datetime="{release["date"]}">{release["date"]}</time></p>'
            f'<p>{release["downloads"]} descargas de archivos en esta versión según GitHub.</p></section>'
        )
    license_panel = ""
    if project["license"] not in (None, "NOASSERTION"):
        license_panel = f'<p>Licencia declarada en GitHub <strong>{escape(project["license"])}</strong>.</p>'
    docs_link = f'<a href="{docs_url(project, editorial)}">Documentación</a>'
    category = CONFIG["topics"][editorial.get("category", "other")]
    return f"""
<section class="detail">
  <a href="../../#proyectos">← Volver a proyectos</a>
  <p class="category">{escape(category)}</p>
  <h1>{escape(name)}</h1>
  <p class="lede">{escape(summary)}</p>
  <div class="detail-links"><a class="button" href="{project_url(project)}">Ver código ↗</a>{docs_link}</div>
  <p>{details}</p>
  {license_panel}
</section>
<div class="bento">{flow_panel}{release_panel}</div>
"""


def build_site(target, generated, snapshot, projects):
    for name in ("style.css", "site.js", "site-mark.svg", "social.png"):
        target.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "site" / name, target / name)
    for palette in CONFIG["palette"]:
        name = f"metrics/activity-{palette}.svg"
        write(target / name, (generated / name).read_text(encoding="utf-8"))
    write(target / "index.html", layout(f"{LOGIN} · Dispositivos, servidores y Linux", "", "", overview(snapshot, projects)))
    routes = [""]
    for project, editorial in projects:
        name = project["name"]
        route = f"proyectos/{quote(name, safe='')}/"
        desc = editorial.get("summary") or project["description"] or DESCRIPTION
        title = editorial.get("label", name)
        write(target / f"proyectos/{name}/index.html", layout(f"{title} · {LOGIN}", route, "../../", detail(project, editorial), desc))
        routes.append(route)
    write(target / "404.html", layout(f"Página no encontrada · {LOGIN}", "404.html", BASE,
          f'<section class="detail"><h1>Página no encontrada</h1><a href="{BASE}">Volver al inicio</a></section>'))
    sitemap = "".join(f"<url><loc>{BASE}{route}</loc></url>" for route in routes)
    write(target / "sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sitemap}</urlset>\n')
    write(target / "robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n")
    write(target / ".nojekyll", "")
