"""Verify deterministic builds, document links, SVGs and portfolio routes."""
import argparse
from datetime import date
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import tempfile
from urllib.parse import unquote, urlsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

from build import BASE, ROOT, generate
from portfolio import build_site


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.urls = []
        self.ids = set()
        self.headings = 0
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if identity := values.get("id"):
            assert identity not in self.ids, f"Duplicate ID {identity}"
            self.ids.add(identity)
        if tag == "h1":
            self.headings += 1
        for attribute in ("src", "href", "srcset"):
            if values.get(attribute):
                self.urls.append(values[attribute])
        if tag == "img":
            assert values.get("alt"), "Image missing alternative text"


def check_url(value, source, site, pages, external):
    if value.startswith(BASE):
        url = urlsplit(value.removeprefix(BASE))
        folder = site
    else:
        url = urlsplit(value)
        folder = source.parent
        if url.scheme:
            assert url.scheme == "https", value
            external.add(url._replace(fragment="").geturl())
            return
    target = (folder / unquote(url.path)).resolve() if url.path else (folder if value.startswith(BASE) else source)
    if value == BASE or target.is_dir():
        target = target / "index.html"
    assert target.is_file(), f"{source.name}: missing {value}"
    if url.fragment and target in pages:
        assert unquote(url.fragment) in pages[target].ids, f"{source.name}: missing fragment {value}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", help="Check public external links")
    args = parser.parse_args()
    snapshot = json.loads((ROOT / "data/snapshot.json").read_text(encoding="utf-8"))
    weeks = snapshot["weeks"]
    days = [date.fromisoformat(week["start"]) for week in weeks]
    assert len(weeks) == 4 and days[0].weekday() == 0
    assert all((end - start).days == 7 for start, end in zip(days, days[1:]))
    assert all(week["count"] >= 0 for week in weeks)
    assert len({p["name"] for p in snapshot["projects"]}) == len(snapshot["projects"])
    external = set()
    with tempfile.TemporaryDirectory() as directory:
        generated = Path(directory) / "generated"
        site = Path(directory) / "site"
        projects = generate(snapshot, generated)
        build_site(site, generated, snapshot, projects)
        for actual in generated.rglob("*"):
            if not actual.is_file():
                continue
            assert actual.read_bytes() == (ROOT / actual.relative_to(generated)).read_bytes(), f"Stale {actual.name}"
            if actual.suffix == ".svg":
                ET.parse(actual)
        readme = ROOT / "README.md"
        body = readme.read_text(encoding="utf-8")
        assert "{{" not in body and len(re.findall(r"^# ", body, re.M)) == 1
        headings = {
            re.sub(r"[^\w-]", "", title.lower().replace(" ", "-"))
            for title in re.findall(r"^#+ (.+)$", body, re.M)
        }
        references = re.findall(r'\]\(([^ )]+)\)|(?:srcset|src)="([^"]+)"', body)
        for markdown, image in references:
            value = markdown or unescape(image)
            if value.startswith("#"):
                assert value[1:] in headings, f"Invalid README anchor {value}"
            else:
                check_url(value, readme, site, {}, external)
                image_url = urlsplit(value)
                if not image_url.scheme and image_url.path.endswith(".svg"):
                    ET.parse(ROOT / unquote(image_url.path))
        pages = {path: Page(path) for path in site.rglob("*.html")}
        assert len(pages) == len(projects) + 2
        for path, page in pages.items():
            assert page.headings == 1, path
            for value in page.urls:
                check_url(value, path, site, pages, external)
        ET.parse(site / "sitemap.xml")
        ET.parse(site / "site-mark.svg")
    if args.online:
        for url in sorted(external):
            with urlopen(Request(url, headers={"User-Agent": "moder-io-link-check"}), timeout=20) as response:
                assert response.status == 200, url
        print(f"Checked {len(external)} external URLs.")
    print(f"Validated README, SVG assets and {len(pages)} portfolio pages.")


if __name__ == "__main__":
    main()
