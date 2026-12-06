"""Generate GitHub Markdown, local SVGs and the static portfolio."""
import argparse
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "data/profile.json").read_text(encoding="utf-8"))
LOGIN = CONFIG["login"]
PROFILE = CONFIG["url"]
BASE = CONFIG["portfolio"]
CODE_STYLE = 'font-family="ui-monospace, SFMono-Regular, Consolas, monospace"'
BODY_STYLE = 'font-family="system-ui, -apple-system, sans-serif"'


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def svg(width, height, title, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img">'
        f'<title>{escape(title)}</title>{body}</svg>\n'
    )


def svg_text(x, y, text, color, size, style=BODY_STYLE, **attributes):
    extra = " ".join(f'{key.replace("_", "-")}="{escape(str(value))}"' for key, value in attributes.items())
    return f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" {style} {extra}>{escape(str(text))}</text>'


def banner(colors):
    title = "Dispositivos conectados. Herramientas prácticas."
    bg, ink, accent = (colors[key] for key in ("background", "ink", "accent"))
    body = f'''
  <defs>
    <pattern id="grid" width="36" height="36" patternUnits="userSpaceOnUse">
      <path d="M36 0H0V36" fill="none" stroke="{colors["muted"]}" opacity=".16"/>
    </pattern>
    <linearGradient id="fade"><stop stop-color="{bg}"/><stop offset="1" stop-color="{bg}" stop-opacity="0"/></linearGradient>
  </defs>
  <rect x="1" y="1" width="918" height="242" rx="22" fill="{bg}" stroke="{colors["muted"]}" stroke-opacity=".38"/>
  <rect x="2" y="2" width="916" height="240" rx="21" fill="url(#grid)"/>
  <rect x="2" y="2" width="710" height="240" rx="21" fill="url(#fade)"/>
  <path d="M660 69h51l31 52h86m-168 52h51l31-52m86 0 25-35m-25 35 25 35"
        fill="none" stroke="{accent}" stroke-width="2" opacity=".8"/>
  <g fill="{bg}" stroke="{accent}" stroke-width="2">
    <circle cx="660" cy="69" r="7"/><circle cx="660" cy="173" r="7"/>
    <circle cx="742" cy="121" r="10"/><circle cx="828" cy="121" r="7"/>
    <circle cx="853" cy="86" r="5"/><circle cx="853" cy="156" r="5"/>
  </g>
  <style>
    @media (prefers-reduced-motion: no-preference) {{
      .cursor {{ animation: pulse 2s ease-out 2; }}
      @keyframes pulse {{ 50% {{ opacity: .25; }} }}
    }}
  </style>
  <rect class="cursor" x="416" y="71" width="13" height="47" rx="3" fill="{accent}"/>
  {svg_text(46, 118, LOGIN, ink, 69, CODE_STYLE, font_weight="700")}
  {svg_text(48, 170, title, accent, 23)}
'''
    return svg(920, 244, f"{LOGIN} · {title}", body)


def card(project, colors):
    ink, accent = colors["ink"], colors["accent"]
    body = (
        f'<rect x="1" y="1" width="438" height="114" rx="16" fill="{colors["surface"]}" '
        f'stroke="{colors["muted"]}" stroke-opacity=".45"/>'
        f'<rect x="18" y="23" width="70" height="70" rx="14" fill="{colors["background"]}" stroke="{accent}"/>'
        + svg_text(36, 67, project["mark"], accent, 23, CODE_STYLE, font_weight="700")
        + svg_text(108, 53, project["label"], ink, 25, font_weight="700")
        + svg_text(108, 81, " / ".join(project["stack"][:3]), colors["muted"], 14, CODE_STYLE)
    )
    return svg(440, 116, project["label"], body)


def chart(weeks, colors):
    caption = "Eventos públicos de proyectos · 4 semanas UTC"
    accent, muted = colors["accent"], colors["muted"]
    body = [
        f'<rect width="720" height="194" rx="16" fill="{colors["surface"]}"/>',
        svg_text(24, 34, caption, colors["ink"], 20, font_weight="700"),
        '<path d="M24 144h672" stroke="' + muted + '" opacity=".4"/>',
    ]
    peak = max(1, *(week["count"] for week in weeks))
    for index, week in enumerate(weeks):
        x = 25 + index * 168
        count = week["count"]
        height = max(2, round(count * 70 / peak))
        body.append(f'<rect x="{x}" y="{144 - height}" width="96" height="{height}" rx="5" fill="{accent}" opacity="{1 if count else .35}"/>')
        if count:
            body.append(svg_text(x + 48, 137 - height, count, colors["ink"], 13, CODE_STYLE, text_anchor="middle"))
        body.append(svg_text(x, 169, week["start"][5:], muted, 13, CODE_STYLE))
    return svg(720, 194, caption, "".join(body))


def chart_description(weeks):
    counts = (
        f'{week["start"][8:10]}/{week["start"][5:7]} ({week["count"]})'
        for week in weeks
    )
    return "Eventos públicos por semana UTC, con fecha de inicio y recuento. " + ", ".join(counts)


def picture(dark, light, alt, width):
    return (
        "<picture>\n"
        f'  <source media="(prefers-color-scheme: dark)" srcset="{dark}">\n'
        f'  <img src="{light}" alt="{escape(alt)}" width="{width}">\n'
        "</picture>"
    )


def project_url(project):
    return f'{PROFILE}/{quote(project["name"], safe="")}'


def docs_url(project, editorial):
    branch = quote(project["branch"], safe="")
    url = project_url(project)
    if "docs" in editorial:
        return f'{url}/tree/{branch}/{editorial["docs"]}'
    if "docs_file" in editorial:
        return f'{url}/blob/{branch}/{editorial["docs_file"]}'
    return f"{url}#readme"


def release_url(project):
    return f'{project_url(project)}/releases/tag/{quote(project["release"]["tag"], safe="")}'


def readme(snapshot, projects):
    blocks = []
    for project, editorial in projects:
        if not editorial:
            continue
        name = editorial["label"]
        block = [
            f"### {name}",
            picture(
                f'assets/branding/{project["name"]}-dark.svg',
                f'assets/branding/{project["name"]}-light.svg',
                f"Tarjeta de {name}",
                440,
            ),
            editorial["summary"],
        ]
        links = [f'[Repositorio]({project_url(project)})']
        links.append(f'[Documentación]({docs_url(project, editorial)})')
        if project["release"]:
            tag = project["release"]["tag"]
            links.append(f'[Versión {tag}]({release_url(project)})')
        if project["license"] not in (None, "NOASSERTION"):
            links.append(project["license"])
        block.append(" · ".join(links))
        blocks.append("\n\n".join(block))

    stack = [
        "| Área | Tecnologías | Evidencia |",
        "| --- | --- | --- |",
    ]
    for row in CONFIG["stack"]:
        evidence = [
            f'[{editorial["label"]}]({project_url(project)})'
            for project, editorial in projects if editorial and project["name"] in row["projects"]
        ]
        if evidence:
            stack.append(f'| {row["label"]} | {", ".join(row["tools"])} | {", ".join(evidence)} |')
    values = (
        f'**{snapshot["public_repos"]} repositorios públicos** · **{snapshot["followers"]} seguidores** · '
        f'**{snapshot["stars"]} estrellas de proyectos** · **{snapshot["forks"]} forks de proyectos**'
    )
    recent_repos = {row["name"] for row, _ in projects}
    relationship = ""
    if set(CONFIG["listen"]) <= recent_repos:
        relationship = "Nexo y Nexo PC llevan los mismos flujos de administración a Android y Fedora.\n\n"
    relationship += (
        "Colaboré en [Study Hub](https://github.com/moder-endu/Study-Hub), "
        "con aportaciones a la [distribución multiplataforma](https://github.com/moder-endu/Study-Hub/pull/1) "
        "y al [workflow de compilación](https://github.com/moder-endu/Study-Hub/pull/3)."
    )
    parts = {
        "banner": picture("assets/branding/banner-dark.svg", "assets/branding/banner-light.svg", LOGIN, 920),
        "projects": "\n\n".join(blocks), "relationship": relationship.strip(), "stack": "\n".join(stack),
        "profile": PROFILE, "portfolio": BASE,
        "activity": "\n\n".join([
            values, picture("metrics/activity-dark.svg", "metrics/activity-light.svg", chart_description(snapshot["weeks"]), 720),
            "El gráfico cuenta eventos públicos de push, pull requests, revisiones, issues y releases devueltos por GitHub para los proyectos del catálogo y Study Hub. La semana en curso puede estar incompleta.",
        ]),
    }
    template = (ROOT / "templates/README.md").read_text(encoding="utf-8")
    return re.sub(r"\{\{(\w+)\}\}", lambda match: parts[match[1]], template)


def generate(snapshot, output):
    configured = {editorial["repo"]: editorial for editorial in CONFIG["projects"]}
    projects = [(project, configured.get(project["name"], {})) for project in snapshot["projects"]]
    for color, palette in CONFIG["palette"].items():
        write(output / f"assets/branding/banner-{color}.svg", banner(palette))
        write(output / f"metrics/activity-{color}.svg", chart(snapshot["weeks"], palette))
        for project, editorial in projects:
            if editorial:
                write(output / f'assets/branding/{project["name"]}-{color}.svg', card(editorial, palette))
    write(output / "README.md", readme(snapshot, projects))
    return projects


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT)
    parser.add_argument("--site", type=Path, help="Build a Pages artifact into this directory")
    args = parser.parse_args()
    snapshot = json.loads((ROOT / "data/snapshot.json").read_text(encoding="utf-8"))
    projects = generate(snapshot, args.output)
    if args.site:
        from portfolio import build_site
        build_site(args.site, args.output, snapshot, projects)


if __name__ == "__main__":
    main()
