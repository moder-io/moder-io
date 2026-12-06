"""Generate local activity SVGs and the static portfolio."""
import argparse
from html import escape
import json
from pathlib import Path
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


def chart(weeks, colors, width=720, caption="Eventos públicos de proyectos · 4 semanas UTC"):
    accent, muted = colors["accent"], colors["muted"]
    slot = (width - 48) / len(weeks)
    bar = round(slot * 4 / 7)
    body = [
        f'<rect width="{width}" height="194" rx="16" fill="{colors["surface"]}"/>',
        svg_text(24, 34, caption, colors["ink"], 20, font_weight="700"),
        f'<path d="M24 144h{width - 48}" stroke="{muted}" opacity=".4"/>',
    ]
    peak = max(1, *(week["count"] for week in weeks))
    for index, week in enumerate(weeks):
        x = 25 + round(index * slot)
        count = week["count"]
        height = max(2, round(count * 70 / peak))
        body.append(f'<rect x="{x}" y="{144 - height}" width="{bar}" height="{height}" rx="5" fill="{accent}" opacity="{1 if count else .35}"/>')
        if count:
            body.append(svg_text(x + bar // 2, 137 - height, count, colors["ink"], 13, CODE_STYLE, text_anchor="middle"))
        body.append(svg_text(x, 169, week["start"][5:], muted, 13, CODE_STYLE))
    return svg(width, 194, caption, "".join(body))


def chart_description(weeks):
    counts = (
        f'{week["start"][8:10]}/{week["start"][5:7]} ({week["count"]})'
        for week in weeks
    )
    return "Eventos públicos por semana UTC, con fecha de inicio y recuento. " + ", ".join(counts)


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


def generate(snapshot, output):
    configured = {editorial["repo"]: editorial for editorial in CONFIG["projects"]}
    projects = [(project, configured.get(project["name"], {})) for project in snapshot["projects"]]
    for color, palette in CONFIG["palette"].items():
        write(output / f"metrics/activity-{color}.svg", chart(snapshot["weeks"], palette))
    readme_palette = {
        "surface": "#171226", "ink": "#e3d1ff", "muted": "#c9bbdb", "accent": "#b88aff",
    }
    write(output / "metrics/readme-activity.svg", chart(
        snapshot["weeks"], readme_palette, width=495, caption="Actividad pública · 4 semanas UTC",
    ))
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
