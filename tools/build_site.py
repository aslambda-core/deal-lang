"""Assemble the static DEAL site from data files only. Requires Python 3.11+."""

import argparse
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import stat
import subprocess
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree

ORIGIN = "https://deal-lang.lteam.ru/"
PAGES = ("index", "benchmark", "challenge", "docs", "download", "releases", "split")
FILES = tuple(prefix + page + ".html" for prefix in ("", "en/", "cn/") for page in PAGES) + (
    "bench.js", "challenge.css", "challenge.js", "deal.js", "play.js", "primery.js",
    "robots.txt", "sitemap.xml", "split.css", "split.js", "stil.css",
)
MAX_FILE_BYTES = 1024 * 1024
MAX_SITE_BYTES = 6 * MAX_FILE_BYTES

# Reject common accidental disclosures before creating the output directory.
PRIVATE = re.compile(
    r"-----BEGIN [^\n]*PRIVATE KEY|gh[pousr]_[A-Za-z0-9_]{28,}|github_pat_[A-Za-z0-9_]{24,}"
    r"|(?:password|token|secret|api[_-]?key)\s*[:=]\s*['\"]?[A-Za-z0-9_+/.-]{12,}"
    r"|authorization\s*:\s*(?:Basic|Bearer)|https?://[^/\s]+@"
    r"|(?<![a-z])[a-z]:[\\/]|file://|/Users/|/home/|localhost|127\.0\.0\.1"
    r"|\\\\[a-z0-9._-]+\\[a-z0-9._-]+|https?://(?:0\.0\.0\.0|\[::1\])",
    re.IGNORECASE,
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def checked(path: Path):
    info = path.lstat()
    flags = getattr(info, "st_file_attributes", 0)
    require(not stat.S_ISLNK(info.st_mode) and not flags & stat.FILE_ATTRIBUTE_REPARSE_POINT,
            f"Links and reparse points are not allowed: {path.name}")
    return info


def read_files(source: Path) -> dict[str, bytes]:
    require(stat.S_ISDIR(checked(source).st_mode), "Expected a repository directory")
    website = source / "website"
    expected = set(FILES) - {"deal.js"}
    for subdir in ("", "cn", "en"):
        folder = website / subdir
        require(stat.S_ISDIR(checked(folder).st_mode), f"Invalid site directory: {subdir}")
        wanted = {Path(key).name for key in expected if Path(key).parent == Path(subdir)}
        if not subdir:
            wanted.update(("cn", "en"))
        actual = {p.name for p in folder.iterdir()}
        require(actual == wanted, f"Unexpected or missing site entries in {subdir or '/'}: "
                                  f"{sorted(actual ^ wanted)}")

    content = {}
    total = 0
    for name in FILES:
        path = (source if name == "deal.js" else website) / name
        info = checked(path)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"Expected a plain file: {name}")
        require(0 < info.st_size <= MAX_FILE_BYTES, f"Invalid file size: {name}")
        with path.open("rb") as stream:
            raw = stream.read(MAX_FILE_BYTES + 1)
        require(len(raw) == info.st_size, f"File changed while reading: {name}")
        total += len(raw)
        require(total <= MAX_SITE_BYTES, "Site is too large")
        text = raw.decode("utf-8-sig")
        require(text.strip() and "\x00" not in text, f"Empty or binary file: {name}")
        require(not PRIVATE.search(text), f"Possible private material in {name}")
        content[name] = raw
    return content


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        require(tag != "base", "Custom base URLs are not supported")
        for key, value in attrs:
            if key == "id" or (tag == "a" and key == "name"):
                self.ids.add(value)
            if key in ("href", "src", "action", "poster"):
                self.links.append((value, tag not in ("a", "area")))


def resolve_link(name, link, resource=False):
    require(link and link.strip() == link and "\\" not in link, f"Invalid link in {name}")
    url = urlsplit(urljoin(ORIGIN + name, link))
    require(url.scheme == "https" and url.netloc, f"Invalid URL in {name}")
    if url.netloc != urlsplit(ORIGIN).netloc:
        require(not resource and url.netloc in ("github.com", "gitflic.ru", "t.me", "lteam.ru"),
                f"Unexpected external address in {name}")
        return None, None
    target = unquote(url.path).removeprefix("/")
    if not target or target.endswith("/"):
        target += "index.html"
    require(target in FILES, f"Missing internal target in {name}: {target}")
    return target, unquote(url.fragment)


def validate_links(content):
    docs = {}
    for name, data in content.items():
        text = data.decode("utf-8-sig")
        if name.endswith(".html"):
            page = Page()
            page.feed(text)
            page.close()
            docs[name] = page
        elif name.endswith(".css"):
            for link in re.findall(r"""url\(\s*['"]?([^'")\s]+)""", text, re.IGNORECASE):
                resolve_link(name, link, resource=True)
    for name, page in docs.items():
        for link, resource in page.links:
            target, anchor = resolve_link(name, link, resource)
            if anchor and target in docs:
                require(anchor in docs[target].ids, f"Missing anchor in {name}: {link}")

    sitemap = content["sitemap.xml"].decode("utf-8-sig")
    require("<!DOCTYPE" not in sitemap.upper(), "Unexpected sitemap declaration")
    root = ElementTree.fromstring(sitemap)
    locations = [node.text for node in root.findall(".//{*}loc")]
    mapped = [resolve_link("sitemap.xml", url, resource=True)[0] for url in locations]
    require(sorted(mapped) == sorted(docs), "Sitemap must list each page exactly once")
    require(("Sitemap: " + ORIGIN + "sitemap.xml") in content["robots.txt"].decode("utf-8-sig").splitlines(),
            "Missing sitemap in robots.txt")


def build(source: Path, output: Path, sha: str):
    """Validate a source snapshot and materialize it in a new directory."""
    require(isinstance(sha, str) and re.fullmatch(r"[a-fA-F0-9]{40}", sha), "Invalid commit ID")
    require(not output.exists() and not output.is_symlink(), "Output must be a new directory")
    for folder in output.absolute().parents:
        if folder.exists():
            require(stat.S_ISDIR(checked(folder).st_mode), "Invalid output parent")
    content = read_files(source)
    validate_links(content)
    output.mkdir(parents=True, exist_ok=False)
    for lang in ("cn", "en"):
        (output / lang).mkdir()
    content["revision.json"] = (json.dumps({"commit": sha}) + "\n").encode("utf-8")
    for name, raw in content.items():
        with (output / name).open("xb") as stream:
            stream.write(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1]
    sha = os.environ.get("GITHUB_SHA")
    if sha is None:
        sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source, text=True).strip()
    build(source, args.output, sha)
    print(f"WEBSITE BUILD PASS: {len(FILES) + 1} files for {sha}")


if __name__ == "__main__":
    main()
