"""On-demand art shelf. Inspect variants before requesting one. Never runs imported files."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
from zipfile import ZipFile

AGENT = "ZennyHarness/1.3 (https://github.com/khoa412729/Fundamentals; Art Studio)"
HOSTS = {"api.polyhaven.com", "dl.polyhaven.org", "ambientcg.com",
         "acg-download.struffelproductions.com", "api.github.com", "raw.githubusercontent.com",
         "extensions.blender.org"}
POLY = "https://api.polyhaven.com/"
AMBIENT = "https://ambientcg.com/api/v2/full_json?"
FONTS = "https://api.github.com/repos/google/fonts/contents/ofl/"
EXTENSIONS = "https://extensions.blender.org/api/v1/extensions/"
PAGES = {
    "kenney": "https://kenney.nl/assets?q=",
    "quaternius": "https://quaternius.com/",
    "opengameart": "https://opengameart.org/art-search-advanced?keys=",
    "krita": "https://docs.krita.org/en/resources_page.html",
    "material": "https://www.materialmaker.org/materials",
}
SOURCES = ["poly", "ambient", "font", "extension"]


def check_url(url):
    u = urlsplit(url)
    if u.scheme != 'https' or u.netloc not in HOSTS:
        raise ValueError("Unexpected asset origin")
    return url


class Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, check_url(newurl))


def fetch(url):
    return build_opener(Redirect).open(Request(check_url(url), headers={"User-Agent": AGENT}))


def query(url):
    with fetch(url) as response:
        return json.load(response)


def find(source, term):
    if source in PAGES:
        url = PAGES[source]
        return dict(catalog=url + (quote(term) if url.endswith("=") else ""), query=term,
                    action="Select in catalog, check the item license and import the local file")
    if source == "poly":
        return query(POLY + "search?" + urlencode({"q": term}))["results"]
    if source == "ambient":
        data = query(AMBIENT + urlencode({"q": term, "include": "labelData"}))
        return [a["assetId"] for a in data["foundAssets"]]
    if source == 'font':
        return "https://fonts.google.com/?query=" + quote(term)
    return [{key: a[key] for key in ("id", "version", "name", "license", "blender_version_min")}
            for a in query(EXTENSIONS)["data"]
            if term.casefold() in (a['name'] + ' ' + a['id'] + ' ' + a['tagline']).casefold()]


def leaf(name):
    if (not re.fullmatch(r'[\w .,+@\[\]()\-]+', name) or name.endswith((' ', '.'))
            or re.fullmatch(r'(?i)(con|nul|prn|aux|com\d|lpt\d)(\..*)?', name)):
        raise ValueError("Expected plain file name")
    return name


def relative(name):
    return Path(*(leaf(part) for part in name.split("/")))


def variants(source, key):
    if not re.fullmatch(r'[a-zA-Z0-9_-]+', key):
        raise ValueError("Use a catalog id")
    if source == "poly":
        for role, levels in query(POLY + "files/" + key).items():
            for level, formats in levels.items():
                if not isinstance(formats, dict):
                    continue
                for fmt, part in formats.items():
                    if not isinstance(part, dict) or 'url' not in part:
                        continue
                    yield dict(variant='/'.join((role, level, fmt)), license="CC0-1.0",
                               page="https://polyhaven.com/a/" + key, files=[
                                   dict(name=name, url=f["url"],
                                        size=f["size"], md5=f["md5"])
                                   for name, f in [(Path(urlsplit(part["url"]).path).name, part),
                                                   *part.get("include", {}).items()]])
    elif source == "ambient":
        for a in query(AMBIENT + urlencode(dict(id=key, include='downloadData')))["foundAssets"]:
            if a["assetId"] != key:
                continue
            for folder in a['downloadFolders'].values():
                for group in folder['downloadFiletypeCategories'].values():
                    for f in group['downloads']:
                        yield dict(variant=f["fileName"], license="CC0-1.0", page=a["shortLink"],
                                   files=[dict(name=f["fileName"], size=f["size"], url=f["downloadLink"])])
    elif source == "font":
        items = query(FONTS + key)
        def file(row):
            return dict(name=row["name"], size=row["size"], url=row["download_url"], git=row["sha"])
        notice = next(file(row) for row in items if row['name'] == 'OFL.txt')
        for row in items:
            if row["name"].endswith((".ttf", ".otf")):
                yield dict(variant=row["name"], license="OFL (retain OFL.txt)", page=row["html_url"],
                           files=[file(row), notice])
    elif source == "extension":
        for a in query(EXTENSIONS)["data"]:
            if a["id"] == key:
                yield dict(variant=a["version"], license=a["license"], page=EXTENSIONS,
                           files=[dict(name=key + ".zip", url=a["archive_url"], size=a["archive_size"],
                                       sha256=a["archive_hash"].removeprefix("sha256:"))])


def digest(path, item):
    size = path.stat().st_size
    if size != item["size"]:
        raise ValueError("Asset length mismatch")
    hashes = {"sha256": hashlib.sha256()}
    if "md5" in item:
        hashes["md5"] = hashlib.md5(usedforsecurity=False)
    if "git" in item:
        hashes["git"] = hashlib.sha1(f"blob {size}\0".encode(), usedforsecurity=False)
    with path.open("rb") as stream:
        for data in iter(lambda: stream.read(1024 * 256), b''):
            for h in hashes.values():
                h.update(data)
    for k, h in hashes.items():
        if k in item and h.hexdigest() != item[k]:
            raise ValueError("Asset checksum mismatch")
    return hashes["sha256"].hexdigest()


def verify(folder):
    index = folder / "credit.json"
    if index.resolve() != folder.resolve() / index.name:
        raise ValueError("Unexpected receipt link")
    receipt = json.loads(index.read_bytes())
    for f in receipt["files"]:
        path = folder / relative(f["name"])
        if path.resolve() != folder.resolve() / relative(f["name"]) or digest(path, f) != f["sha256"]:
            raise ValueError("Changed asset")
    return receipt


def cache(root, source, key, variant, local=None):
    ref = hashlib.sha256(json.dumps([source, key, variant]).encode()).hexdigest()
    folder = root / ref
    if folder.exists():
        if folder.resolve() != root.resolve() / ref:
            raise ValueError("Unexpected cache link")
        receipt = verify(folder)
        if receipt["source"] != source or receipt["id"] != key or (not local and receipt["variant"] != variant):
            raise ValueError("Asset identity mismatch")
        return folder, receipt
    if local is None:
        choices = [v for v in variants(source, key) if v['variant'] == variant]
        if len(choices) != 1:
            raise ValueError("Select a unique listed variant")
        receipt = choices[0]
    else:
        receipt = local
    receipt.update(source=source, id=key)
    root.mkdir(parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(dir=root))
    try:
        for f in receipt["files"]:
            target = temp / relative(f["name"])
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as out, (Path(variant).open("rb") if local else fetch(f["url"])) as stream:
                shutil.copyfileobj(stream, out)
            f["sha256"] = digest(target, f)
        with (temp / 'credit.json').open('x', encoding='utf8') as handle:
            json.dump(receipt, handle, indent=2)
        temp.rename(folder)
    finally:
        if temp.exists():
            shutil.rmtree(temp)
    return folder, receipt


def use(folder, destination, maps):
    receipt = verify(folder)
    destination.mkdir()
    shutil.copyfile(folder / 'credit.json', destination / 'credit.json')
    for f in receipt['files']:
        path = folder / f['name']
        if maps and path.suffix.lower() == '.zip':
            with ZipFile(path) as archive:
                for member in archive.namelist():
                    if member.lower().endswith(('.jpg', '.png', '.exr', '.hdr')):
                        with archive.open(member) as src, (destination / leaf(Path(member).name)).open('xb') as out:
                            shutil.copyfileobj(src, out)
        else:
            target = destination / relative(f['name'])
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as out, path.open('rb') as src:
                shutil.copyfileobj(src, out)
    return sorted(p.name for p in destination.iterdir())


def request(action, source, key, variant):
    """The installed surface has no arbitrary URL, destination, command or file parameters."""
    root = Path(os.environ["LOCALAPPDATA"]) / "ZennyHarnessArt" / "assets"
    if source not in SOURCES and source not in PAGES:
        raise ValueError("Unknown collection")
    if action == 'find':
        return dict(status='OBSERVED', source=source, results=find(source, key))
    if action == 'list':
        return dict(status='OBSERVED', source=source, results=list(variants(source, key)))
    if action == 'get' and source in SOURCES:
        folder, record = cache(root, source, key, variant)
        return dict(status='VERIFIED', summary=str(folder), credit=record)
    raise ValueError("Unknown action")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', type=Path, default=Path(os.getenv('LOCALAPPDATA', Path.home())) / 'ZennyHarnessArt' / 'assets')
    sub = ap.add_subparsers(dest='cmd', required=True)
    for cmd in ('find', 'list', 'get'):
        p = sub.add_parser(cmd)
        p.add_argument('source', choices=SOURCES + (list(PAGES) if cmd == 'find' else []))
        p.add_argument('key')
        if cmd == 'get':
            p.add_argument('variant')
    p = sub.add_parser('add')
    p.add_argument('path', type=Path)
    for key in ('page', 'license', 'credit'):
        p.add_argument(key)
    p = sub.add_parser('use')
    p.add_argument('folder', type=Path)
    p.add_argument('destination', type=Path)
    p.add_argument('--maps', action='store_true')
    p = sub.add_parser('reuse')
    p.add_argument('term', nargs='?', default='')
    a = ap.parse_args()
    if a.cmd == 'find':
        return dict(source=a.source, results=find(a.source, a.key))
    if a.cmd == 'list':
        return list(variants(a.source, a.key))
    if a.cmd == 'use':
        return use(a.folder, a.destination, a.maps)
    if a.cmd == 'reuse':
        return [str(p.parent) for p in a.root.glob('*/credit.json')
                if a.term.casefold() in p.read_text(encoding='utf8').casefold()]
    if a.cmd == 'add':
        f = dict(name=a.path.name, size=a.path.stat().st_size)
        f["sha256"] = digest(a.path, f)
        local = dict(files=[f], page=a.page, credit=a.credit, license=a.license)
        folder, data = cache(a.root, 'local', json.dumps(local), str(a.path), local)
    else:
        folder, data = cache(a.root, a.source, a.key, a.variant)
    return dict(folder=str(folder), credit=data)


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
