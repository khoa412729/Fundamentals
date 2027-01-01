"""On-demand art shelf. Inspect variants before requesting one. Never runs imported files."""
import argparse
import hashlib
from http.client import IncompleteRead
from urllib.error import HTTPError
from html import unescape
import json
import os
from pathlib import Path
import re
import shutil
import posixpath
import struct
import tempfile
from urllib.parse import quote, unquote, urlencode, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, HTTPCookieProcessor, Request
from zipfile import ZipFile

IO_IDLE = 30  # seconds per blocked socket operation, not a total transfer deadline
AGENT = "ZennyHarness/1.5 (https://github.com/khoa412729/Fundamentals; Art Studio)"
HOSTS = {"api.polyhaven.com", "dl.polyhaven.org", "ambientcg.com",
         "acg-download.struffelproductions.com", "api.github.com", "raw.githubusercontent.com",
         "drive.google.com", "drive.usercontent.google.com", "extensions.blender.org",
         "fonts.google.com", "kenney.nl", "quaternius.com", "opengameart.org", "krita-artists.org"}
POLY = "https://api.polyhaven.com/"
AMBIENT = "https://ambientcg.com/api/v2/full_json?"
FONTS = "https://api.github.com/repos/google/fonts/contents/ofl/"
EXTENSIONS = "https://extensions.blender.org/api/v1/extensions/"
PAGES = {
    "kenney": "https://kenney.nl/assets?search=",
    "quaternius": "https://quaternius.com/",
    "opengameart": "https://opengameart.org/art-search-advanced?keys=",
    "krita": "https://docs.krita.org/en/resources_page.html",
    "material": "https://www.materialmaker.org/materials",
}
SOURCES = ["poly", "ambient", "font", "extension", *PAGES]


def check_url(url):
    u = urlsplit(url)
    if u.scheme != 'https' or u.netloc not in HOSTS:
        raise ValueError("Unexpected asset origin")
    if u.netloc == "drive.google.com" and not re.fullmatch(r"/drive/folders/[\w-]+", u.path):
        raise ValueError("Expected a public pack folder")
    if u.netloc == "drive.usercontent.google.com" and not (
            u.path == "/download" and re.fullmatch(r"id=[\w-]+&export=download", u.query)):
        raise ValueError("Expected a public file")
    return url


class Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, check_url(newurl))


def fetch(url, *, offset=0, etag=None):
    headers = {"User-Agent": AGENT, "Accept-Encoding":"identity"}
    if offset:
        headers["Range"] = "bytes=%d-" % offset
        if etag:
            headers["If-Range"] = etag
    if urlsplit(url).netloc == "drive.google.com":
        headers["Accept-Language"] = "en"
    return build_opener(Redirect).open(Request(check_url(url), headers=headers),timeout=IO_IDLE)


def query(url):
    with fetch(url) as response:
        return json.load(response)


# Listings are evidence, never executable instructions. Only download a selected
# public file from its own provider. Leave interactive package flows to their sites.
GRAPH_REV = 'bc8ed144edba4229d50913ad485664b7bc40b6af'
GRAPH_ROOT = 'https://api.github.com/repos/RodZill4/material-maker/contents/'
BRUSHES = 'https://krita-artists.org/c/resources/brushes-and-bundles/32.json'


def graphs():
    return [row for row in query(GRAPH_ROOT + 'material_maker/examples?ref=' + GRAPH_REV)
            if row['name'].endswith('.ptex') and row['type'] == 'file']


def page_text(url):
    with fetch(url) as response:
        return response.read().decode('utf8', errors='replace')


def clean(fragment):
    return ' '.join(unescape(re.sub(r'<[^>]*>', ' ', fragment)).split())


def catalog(source, term):
    words = term.casefold().split()
    def match(text):
        return all(s in text.casefold() for s in words)
    if source == 'material':
        return [dict(id=Path(row['name']).stem, page=row['html_url'], bytes=row['size'])
                for row in graphs() if match(row['name'].replace('_', ' '))]
    if source == 'krita':
        return [dict(id=str(t['id']), title=t['title'], page='https://krita-artists.org/t/'+str(t['id']))
                for t in query(BRUSHES)['topic_list']['topics'] if match(t['title'])]
    url = PAGES[source] + (quote(term) if source != 'quaternius' else '')
    rows = {}
    page = unescape(page_text(url))
    if source == 'quaternius':
        for key, name in re.findall(r'/packs/([\w-]+)\.html.+?class="PackText">([^<]+)', page, re.S):
            if match(name + ' ' + key):
                rows[key] = clean(name)
    elif source == 'kenney':
        for key in re.findall(r"""href=['"](?:https://kenney.nl)?/assets/([\w-]+)['"]""", page):
            if key != 'random':
                rows[key] = key.replace('-', ' ')
    else:
        for key, title in re.findall(r'art-preview-title"><a href="/content/([\w-]+)">(.*?)</a>', page):
            rows[key] = clean(title)
    return dict(catalog=url, items=[dict(id=k, title=v) for k, v in rows.items()])


DRIVE = "https://drive.google.com/drive/folders/"
FILE = "https://drive.usercontent.google.com/download?"
CC0 = "https://creativecommons.org/publicdomain/zero/1.0/"


def drive_file(name, file_id):
    return dict(name=leaf(name), url=FILE + urlencode(dict(id=file_id, export='download')))


def drive_entries(folder):
    # Only publicly listed downloads, no credentials, confirmation or quota bypass.
    text = page_text(folder)
    for tag, row in re.findall(r'(<tr\s+data-selectable\b[^>]*>)(.*?)</tr>', text, re.S):
        fid = re.search(r'data-id="([\w-]+)"', tag)
        item = re.search(r'<strong\b[^>]*>(.*?)</strong>', row, re.S)
        if fid and item and 'aria-label="Download"' in row:
            yield fid[1], clean(item[1]), ' Shared folder"' in row


# Only these pack-level CC0 notices were checked. The mirrors are explicitly
# selected, never a silent fallback or a source of store-only editions.
PACKS = {'modularstreets':'street-pack', 'farmanimal':'farm-animals'}
PACK_REV = '85064399bbdacc0e8cc50807179490314bc4ff1c'
PACK_REPO = 'tilakpatell/tilakverse-assets'


def pack_mirror(info, pack):
    prefix = 'quaternius/'+PACKS[pack]+'/'
    base = 'https://raw.githubusercontent.com/' + PACK_REPO + '/' + PACK_REV + '/'
    tree = query('https://api.github.com/repos/'+PACK_REPO+'/git/trees/'+PACK_REV+'?recursive=1')
    def file(row):
        return dict(name=leaf(Path(row['path']).name), size=row['size'], git=row['sha'],
                    url=base + quote(row['path']))
    notice = next(file(row) for row in tree['tree'] if row['path'] == prefix+'License.txt')
    for row in tree['tree']:
        if row['path'].startswith(prefix+'FBX/') and row['path'].lower().endswith('.fbx'):
            model = file(row)
            yield dict(info, mirror=PACK_REPO, revision=PACK_REV, variant=model['name'],
                       files=[model, notice])


def quaternius(key):
    pack, *path = key.split('--')
    page = PAGES['quaternius'] + 'packs/' + pack + '.html'
    text = page_text(page)
    folder = re.search(r"""window\.open\(['"](https://drive\.google\.com/drive/folders/[\w-]+)(?:\?usp=sharing)?['"]""", text)
    licensed = CC0 in text
    info = dict(page=page, license='CC0-1.0' if licensed else 'Check pack terms', author='Quaternius')
    if licensed and pack in PACKS:
        if path == ['mirror']:
            yield from pack_mirror(info, pack)
            return
        if not path:
            yield dict(info, mirror=PACK_REPO, id=pack+'--mirror', action='list')
    if not folder or not licensed:
        shop = re.search(r'https://quaternius\.itch\.io/[a-zA-Z0-9_-]+', text)
        yield dict(info, store=shop[0] if shop else page,
                   action='Choose the free edition on the publisher page and use add for local import.')
        return
    current = folder[1]
    for depth in range(len(path)+1):
        children = {}
        files = []
        for fid, name, directory in drive_entries(current):
            if directory:
                slug = re.sub(r'[^a-z0-9_]+', '-', name.lower()).strip('-')
                if slug:
                    children.setdefault(slug, []).append((name, DRIVE + fid))
            elif Path(name).suffix.lower() in {'.fbx', '.glb', '.obj', '.mtl', '.blend', '.zip', '.png', '.jpg'}:
                files.append(drive_file(name, fid))
        if depth == len(path):
            break
        choices = children.get(path[depth], [])
        if len(choices) != 1:
            raise ValueError('Use a listed Quaternius subfolder ID')
        current = choices[0][1]
    if not files and not children:
        yield dict(info, folder=current, action='No public files recognized. Check the pack page.')
    for slug, matches in children.items():
        for name, link in matches:
            if len(matches) == 1:
                yield dict(info, folder=link, title=name, id=key+'--'+slug, action='list')
            else:
                yield dict(info, folder=link, title=name, action='Choose on the publisher page')
    for file in files:
        yield dict(info, folder=current, variant=file['name'], files=[file])


def brushes(key):
    if not key.isdecimal():
        raise ValueError('Choose a topic ID')
    page = 'https://krita-artists.org/t/'+key
    topic = query(page+'.json')
    if topic.get('category_id') != 32 or topic.get('id') != int(key):
        raise ValueError('Choose a Brushes and Bundles topic')
    post = topic['post_stream']['posts'][0]
    text = post['cooked']
    info = dict(page=page, title=topic['title'], author=post['username'],
                license='Check original brush terms. No redistribution rights inferred.')
    notices = re.findall(r'https://creativecommons\.org/(?:licenses/[a-z-]+|publicdomain/zero)/[0-9.]+/', text)
    if notices:
        info['licenseReferences'] = sorted(set(notices))
    # Named attachments in the original post, excluding previews and replies.
    files = {}
    for href, label in re.findall(r'<a\b[^>]*?\shref="([^"]+)"[^>]*>(.*?)</a>', text, re.S):
        name = clean(label)
        if Path(name).suffix.lower() not in {'.kpp','.bundle','.abr','.zip'}:
            continue
        drive = re.fullmatch(r'https://drive\.google\.com/file/d/([\w-]+)/view(?:\?[^#]*)?', href)
        upload = re.fullmatch(r'(?:https://krita-artists\.org)?(/uploads/default/[\w/-]+\.(kpp|bundle|abr|zip))', href, re.I)
        if drive:
            files[href] = drive_file(name, drive[1])
        elif upload and name.lower().endswith('.' + upload[2].lower()):
            files[href] = dict(name=leaf(name), url='https://krita-artists.org'+upload[1])
    for file in files.values():
        yield dict(info, variant=file['name'], files=[file])
    if not files:
        yield dict(info, action='Choose the bundle on the original post and import with add.')


def kenney_link(text):
    for tag in re.findall(r'<a\b[^>]*>', text):
        if re.search(r"""data-download-url=['"]https://kenney\.nl/download-link['"]""", tag):
            match = re.search(r"""data-download-id=['"]([a-fA-F0-9]+)['"]""", tag)
            if match and 'Continue without donating' in text:
                return match[1]


def kenney_download(page):
    # Preserve only the anonymous session for the site's own no-donation link.
    opener = build_opener(Redirect, HTTPCookieProcessor())
    def request(url):
        return opener.open(Request(check_url(url), headers={'User-Agent': AGENT, 'Referer': page}),timeout=IO_IDLE)
    with request(page) as response:
        text = unescape(response.read().decode('utf8'))
    token = kenney_link(text)
    if not token or CC0 not in text:
        raise ValueError('Check pack terms and download on Kenney')
    with request('https://kenney.nl/download-link/'+token) as response:
        url = json.load(response)['url']
    if not re.fullmatch(r'https://kenney\.nl/download/[a-fA-F0-9]+/[a-fA-F0-9]+(?:\?[^\s#]+)?', url):
        raise ValueError('Unexpected Kenney download')
    response = request(url)
    disposition = response.headers.get('Content-Disposition', '')
    if 'filename' in disposition.lower() and '.zip' not in disposition.lower():
        response.close()
        raise ValueError('Expected a Kenney ZIP attachment')
    return response


def check_download(path, file, headers):
    # These listings omit lengths and digests. Reject interstitials and
    # malformed archives before computing a local integrity baseline.
    size = path.stat().st_size
    if not size or size != file.get('size', size) or int(headers.get('Content-Length', size)) != size:
        raise ValueError('Incomplete asset')
    with path.open('rb') as stream:
        data = stream.read(512)
    if 'html' in headers.get('Content-Type', '').lower() or data.lstrip().lower().startswith(b'<'):
        raise ValueError('Provider returned a web page. Check availability or quota on the original page.')
    ext = path.suffix.lower()
    signature = {'.png': b'\x89PNG\r\n\x1a\n', '.kpp': b'\x89PNG\r\n\x1a\n',
                 '.jpg': b'\xff\xd8', '.glb': b'glTF', '.zip': b'PK\x03\x04', '.bundle': b'PK\x03\x04'}
    if not data.startswith(signature.get(ext, b'')):
        raise ValueError('Unexpected asset type')
    if ext == '.fbx' and not data.lstrip().startswith((b'Kaydara FBX Binary', b';', b'FBXHeaderExtension:')):
        raise ValueError('Expected an FBX asset')
    if ext in {'.zip', '.bundle'}:
        with ZipFile(path) as archive:
            if not archive.namelist():
                raise ValueError('Empty archive')
    file['size'] = size


def external_variants(source, key):
    if source == 'material':
        for g in graphs():
            if g['name'] == key+'.ptex':
                notice = query(GRAPH_ROOT+'LICENSE.md?ref='+GRAPH_REV)
                yield dict(variant=g['name'], page=g['html_url'], license='MIT', revision=GRAPH_REV,
                           credit='Rodolphe Suescun and contributors', files=[
                               dict(name=item['name'], size=item['size'], git=item['sha'],
                                    url=item['download_url']) for item in [g, notice]])
        return
    if source == 'krita':
        yield from brushes(key)
        return
    if source == 'quaternius':
        yield from quaternius(key)
        return
    if source == 'kenney':
        page = 'https://kenney.nl/assets/'+key
        text = unescape(page_text(page))
        if CC0 in text and kenney_link(text):
            yield dict(page=page, license='CC0-1.0', author='Kenney',
                       variant=key+'.zip', files=[dict(name=key+'.zip')])
        else:
            yield dict(page=page, action='Check terms on Kenney and import with add.')
        return
    page = 'https://opengameart.org/content/'+key
    text = page_text(page)
    # Exclude thumbnails, licenses on comments and links in free-form descriptions.
    text = text.split('field-name-field-art-preview', 1)[0] + '\n' + text.partition('field-name-field-art-files')[2].split('<!--',1)[0].split('field-name-comment')[0]
    license_names = [clean(x) for x in re.findall(r"""class=['"]license-name['"]>(.*?)</div>""", text)]
    author = re.search(r'field-name-author-submitter.*?href="/users/[^"]+">([^<]+)</a>', text, re.S)
    credit = re.search(r'field-name-field-copyright-notice.*?field-item even">(.*?)</div>', text, re.S)
    if not author or not license_names:
        raise ValueError('Check author and licensing on the original page')
    for url, length, fid, name in re.findall(
            r'<a href="(https://opengameart.org/sites/default/files/[^"]+)" type="[^"]*length=(\d+)" data-fid="(\d+)"[^>]* download="([^"]+)"', text):
        name = unescape(name)
        if Path(name).suffix.lower() not in {'.zip','.7z','.png','.jpg','.jpeg','.webp','.glb','.gltf','.svg','.blend','.obj','.fbx','.aseprite','.ora','.kra'}:
            continue
        yield dict(variant=fid, page=page, license=license_names, author=clean(author[1]),
                   credit=clean(credit[1]) if credit else '', files=[
                       dict(name=leaf(name), url=unescape(url), size=int(length))])


def find(source, term):
    if source in PAGES:
        return catalog(source, term)
    if source == "poly":
        return query(POLY + "search?" + urlencode({"q": term}))["results"]
    if source == "ambient":
        data = query(AMBIENT + urlencode({"q": term, "include": "labelData"}))
        return [a["assetId"] for a in data["foundAssets"]]
    if source == 'font':
        # Only a catalog hint. list/get must resolve real OFL license and file blobs.
        entries = query("https://fonts.google.com/metadata/fonts")["familyMetadataList"]
        matches = []
        for entry in entries:
            family = entry["family"]
            summary = " ".join([family, entry.get("category",""), *entry.get("designers",[]),
                                *entry.get("subsets",[])]).casefold()
            if entry.get("isOpenSource") and all(w in summary for w in term.casefold().split()):
                matches.append(dict(id=re.sub("[^a-z0-9]", "",family.lower()), family=family,
                                    designers=entry.get("designers"),subsets=entry.get("subsets"),
                                    category=entry.get("category"),styles=list(entry.get("fonts",{})),
                                    page="https://fonts.google.com/specimen/"+quote(family)))
        return matches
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
    if source in PAGES:
        yield from external_variants(source, key)
    elif source == "poly":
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
        notices = [file(row) for row in items if row['name'] == 'OFL.txt']
        if len(notices) != 1:
            raise ValueError("Inspect the font license on the family page")
        notice = notices[0]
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
    if "sha1" in item:
        hashes["sha1"] = hashlib.sha1(usedforsecurity=False)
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


def validator(headers):
    # B2's file SHA-1 checks transfer integrity. Keep a separate local SHA-256.
    network_hash = headers.get("X-Bz-Content-Sha1","").lower()
    tag = headers.get("ETag","")
    return (network_hash if re.fullmatch(r"[0-9a-f]{40}",network_hash) else None,
            tag if re.fullmatch(r'"[!#-~]*"',tag) else None)


def partial(root, identity, size):
    """Only reuse immutable, verified prefixes from this listing. Never append to a found path."""
    for state in root.glob(".resume-"+identity+"-*.json"):
        body = state.with_suffix(".part")
        try:
            if any(p.resolve() != root.resolve()/p.name or not p.is_file() or p.stat().st_nlink != 1
                   for p in (state,body)):
                continue
            info = json.loads(state.read_bytes())
            if (info['identity'] == identity and 0 < info['size'] < size
                    and validator({'X-Bz-Content-Sha1':info['sha1'] or '', 'ETag':info['etag'] or ''})
                    == (info['sha1'],info['etag'])
                    and digest(body,dict(size=info['size'],sha256=info['sha256'])) == info['sha256']):
                return state, body, info
        except (KeyError, ValueError, OSError, TypeError, AttributeError):
            continue
    return None


def save_partial(root, identity, target, sha1, etag):
    size = target.stat().st_size
    metadata = dict(identity=identity,size=size,sha256=digest(target,dict(size=size)),
                    sha1=sha1,etag=etag)
    # Publish the small manifest last. An interrupted staging operation is never a cache hit.
    with tempfile.NamedTemporaryFile(dir=root,prefix=".resume-"+identity+"-",suffix=".part",
                                     delete=False) as out:
        body = Path(out.name)
    os.replace(target,body)
    with body.with_suffix(".json").open("x",encoding="utf8") as stream:
        json.dump(metadata,stream)


def transfer(root, target, item):
    size = item.get("size")
    identity = hashlib.sha256(json.dumps(item,sort_keys=True).encode()).hexdigest()
    pinned = any(key in item for key in ("md5","sha256","git"))
    previous = partial(root,identity,size) if size else None
    if previous:
        state,body,old = previous
        if not (pinned or old['sha1'] or old['etag']):
            raise ValueError("Missing transfer validator")
        try:
            stream = fetch(item['url'],offset=old['size'],etag=old['etag'])
        except HTTPError as exc:
            if exc.code not in (412,416):
                raise
            exc.close()
            stream = fetch(item['url'])
    else:
        stream = fetch(item['url'])
    with stream:
        headers = getattr(stream,"headers",{})
        status = getattr(stream,"status",200)
        sha1,etag = validator(headers)
        if 'html' in headers.get("Content-Type","").lower():
            raise ValueError("Provider returned a web page. Check the original page.")
        if status == 206:
            if not previous:
                raise ValueError("Unsolicited partial asset")
            offset = old["size"]
            expected = "bytes %d-%d/%d" % (offset,size-1,size)
            if (headers.get("Content-Range") != expected or
                    old['etag'] and old['etag'] != etag or old['sha1'] and old['sha1'] != sha1):
                raise ValueError("Changed asset or unexpected byte range")
        elif status == 200:
            offset = 0  # If-Range failed or the server only supports full responses.
        else:
            raise ValueError("Unexpected download response")
        if size and int(headers.get('Content-Length',size-offset)) != size-offset:
            raise ValueError("Incorrect provider length")
        def interrupted():
            if size and (pinned or sha1 or etag) and offset < target.stat().st_size < size:
                save_partial(root,identity,target,sha1,etag)
                if previous:
                    state.unlink(missing_ok=True)
                    body.unlink(missing_ok=True)
        with target.open("xb") as out:
            if offset:
                with body.open('rb') as prefix:
                    shutil.copyfileobj(prefix,out)
            # read1 returns available data promptly on slow links. Timeout is per blocked receive.
            read = getattr(stream,'read1',stream.read)
            while True:
                try:
                    block = read(256*1024)
                except (OSError, IncompleteRead, KeyboardInterrupt):
                    out.close()
                    interrupted()
                    raise
                if not block:
                    break
                if size and out.tell()+len(block) > size:
                    raise ValueError("Asset exceeds provider length")
                out.write(block)
        if size and target.stat().st_size < size:
            interrupted()
            raise ValueError("Incomplete asset. Repeat get to recover validated progress.")
        if sha1:
            item['sha1'] = sha1
        if offset:
            item['resumedBytes'] = offset
        if previous:
            digest(target,item)
            state.unlink(missing_ok=True)
            body.unlink(missing_ok=True)
        return {"Content-Length":str(size),"Content-Type":headers.get("Content-Type","")} if offset else headers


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
        choices = [v for v in variants(source, key) if v.get('variant') == variant and v.get("files")]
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
            if local or source == 'kenney':
                with (Path(variant).open("rb") if local else kenney_download(receipt['page'])) as stream:
                    with target.open("xb") as out:
                        shutil.copyfileobj(stream,out)
                    if not local:
                        check_download(target,f,stream.headers)
            else:
                headers = transfer(root,target,f)
                if source in {'krita', 'quaternius', 'ambient'}:
                    check_download(target, f, headers)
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


def cached(root, source, term):
    results, skipped = [], []
    for path in root.glob('*/credit.json'):
        folder = path.parent
        try:
            if folder.is_symlink() or path.resolve() != root.resolve() / folder.name / path.name:
                raise ValueError('Redirected cache')
            metadata = json.loads(path.read_bytes())
            if metadata['source'] != source or term.casefold() not in json.dumps(
                    metadata, ensure_ascii=False).casefold():
                continue
            results.append(dict(folder=str(folder), credit=verify(folder)))
        except (ValueError, OSError, KeyError, TypeError):
            skipped.append(folder.name)
    return dict(status='OBSERVED', results=results, skipped=skipped)


def resource_refs(path):
    """Inspect references as data. Never open a referenced path or contact a URL."""
    ext = path.suffix.lower()
    if ext in ('.gltf','.glb'):
        with path.open("rb") as stream:
            if ext == '.glb':
                magic, version, size, count, kind = struct.unpack('<4sIII4s',stream.read(20))
                if (magic,version,size,kind) != (b'glTF',2,path.stat().st_size,b'JSON') or count>size-20:
                    raise ValueError('Invalid GLB header')
                data = json.loads(stream.read(count))
            else:
                data = json.load(stream)
        for group in ('images','buffers'):
            for entry in data.get(group,[]):
                uri = entry.get('uri')
                if uri and not uri.lower().startswith("data:"):
                    yield group,unquote(uri)
        for codec in data.get("extensionsRequired",[]):
            yield "required extension",codec
    elif ext in ('.obj','.mtl'):
        with path.open(encoding='utf8',errors='replace') as stream:
            for line in stream:
                words = line.split('#')[0].strip().split(None,1)
                if len(words) != 2:
                    continue
                key = words[0].lower()
                if key == 'mtllib' or key.startswith('map_') or key in ('bump','disp','decal','refl'):
                    yield key,words[1].strip('"')
    elif ext == '.ptex':
        todo = [json.loads(path.read_bytes())]
        while todo:
            node = todo.pop()
            if isinstance(node,list):
                todo.extend(node)
            elif isinstance(node,dict):
                for key,value in node.items():
                    if isinstance(value,str) and key in ('image','filename','file','path') and value:
                        yield 'graph reference',value
                    elif key != 'export_paths':
                        todo.append(value)


def project_credits(root, refs):
    """Aggregate a chosen set of cache IDs. Never crawl an arbitrary project tree."""
    assets, dependencies = [],[]
    selections = list(dict.fromkeys(refs.split(',')))
    for ref in selections:
        if not re.fullmatch('[a-f0-9]{64}',ref):
            raise ValueError("Supply comma-separated cache IDs")
        folder = root/ref
        if folder.resolve() != root.resolve()/ref:
            raise ValueError("Redirected asset")
        record = verify(folder)
        if not record['files']:
            raise ValueError("Empty receipt")
        credit = {k:record[k] for k in ('source','variant','page','license','licenseReferences','author',
                                        'credit','revision','mirror') if k in record}
        credit.update(cacheId=ref,files=[dict(name=f['name'],sha256=f['sha256']) for f in record['files']])
        assets.append(credit)
        names = {f['name'] for f in credit['files']}
        for name in sorted(names):
            path = folder / relative(name)
            ext = path.suffix.lower()
            if ext in ('.zip','.bundle','.ora','.kra'):
                with ZipFile(path) as archive:
                    members = archive.namelist()
                    dependencies.append(dict(cacheId=ref,file=name,kind='archive',entries=len(members),
                        notices=[m for m in members if re.search('license|credit|copying|ofl[.]txt',m,re.I)],
                        maps=[m for m in members if re.search('roughness|metalness|normal(gl|dx)|displacement|_color',m,re.I)]))
            elif ext in ('.fbx','.blend','.kpp','.abr'):
                dependencies.append(dict(cacheId=ref,file=name,kind='inspect in host'))
            else:
                for kind,uri in resource_refs(path):
                    rel = posixpath.normpath(posixpath.join(posixpath.dirname(name),uri.replace(chr(92),'/')))
                    dependencies.append(dict(cacheId=ref,file=name,kind=kind,reference=uri,
                                             included=(kind!='required extension' and rel in names)))
    return dict(status="OBSERVED",assets=assets,dependencies=dependencies)


def request(action, source, key, variant):
    """The installed surface has no arbitrary URL, destination, command or file parameters."""
    root = Path(os.environ["LOCALAPPDATA"]) / "ZennyHarnessArt" / "assets"
    if action == 'credits' and source == 'local' and not variant:
        return project_credits(root,key)
    if action == 'reuse' and source in SOURCES + ['local']:
        return cached(root, source, key)
    if source not in SOURCES:
        raise ValueError("Unknown collection")
    if action == 'find':
        return dict(status='OBSERVED', source=source, results=find(source, key))
    if action == 'list':
        return dict(status='OBSERVED', source=source, results=list(variants(source, key)))
    if action == 'get' and source in SOURCES:
        folder, record = cache(root, source, key, variant)
        return dict(status='VERIFIED', summary=str(folder), cacheId=folder.name, credit=record)
    raise ValueError("Unknown action")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', type=Path, default=Path(os.getenv('LOCALAPPDATA', Path.home())) / 'ZennyHarnessArt' / 'assets')
    sub = ap.add_subparsers(dest='cmd', required=True)
    for cmd in ('find', 'list', 'get'):
        p = sub.add_parser(cmd)
        p.add_argument('source', choices=SOURCES)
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
    p = sub.add_parser('credits')
    p.add_argument('ids')
    p = sub.add_parser('reuse')
    p.add_argument('term', nargs='?', default='')
    a = ap.parse_args()
    if a.cmd == 'find':
        return dict(source=a.source, results=find(a.source, a.key))
    if a.cmd == 'list':
        return list(variants(a.source, a.key))
    if a.cmd == 'use':
        return use(a.folder, a.destination, a.maps)
    if a.cmd == 'credits':
        return project_credits(a.root,a.ids)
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
