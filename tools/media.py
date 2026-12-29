#!/usr/bin/env python3
"""Search and download free sound effects, music and images.

  python3 tools/media.py search sfx whoosh
  python3 tools/media.py search music "calm piano"
  python3 tools/media.py get sfx ID
  python3 tools/media.py search images classroom --source openverse

Use the same --source for "get" as for "search".
  freesound  Default. Needs a free API key: the cloud environment's saved
             credential, or FREESOUND_API_KEY on your own computer.
             Downloads are high-quality MP3 previews.
  openverse  Sounds, music and images. No account needed, but it can refuse for
             hours on a shared connection; OPENVERSE_TOKEN lifts that.
  commons    Wikimedia Commons. No account needed; same shared-connection limits.
Only CC0 / public domain results are used: no copyright, no credit needed.
Each download is logged with its credit line in assets/CREDITS.md.
"""
import argparse, html, json, os, re, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ASSETS = Path(os.environ.get("MEDIA_ASSETS") or Path(__file__).resolve().parent.parent / "assets")
OPENVERSE = "https://api.openverse.org/v1"
COMMONS = "https://commons.wikimedia.org/w/api.php"
FREESOUND = "https://freesound.org/apiv2"
FOLDERS = {"sfx": "sfx", "music": "music", "images": "images"}
UA = {"User-Agent": "video-workspace-media/1.0"}


def fetch(url, headers=None):
    try:
        return urllib.request.urlopen(
            urllib.request.Request(url, headers={**UA, **(headers or {})}), timeout=60)
    except urllib.error.HTTPError as e:
        if e.code == 429:
            print("Too many requests from this connection. Try another --source, or wait.", file=sys.stderr)
        sys.exit(f"{urllib.parse.urlsplit(url).netloc} answered HTTP {e.code}: "
                 f"{e.read(300).decode(errors='replace')}")
    except urllib.error.URLError as e:
        sys.exit(f"Could not reach {urllib.parse.urlsplit(url).netloc}: {e.reason}")


def get_json(url, headers=None):
    with fetch(url, headers) as r:
        return json.load(r)


def fs_headers():
    key = os.environ.get("FREESOUND_API_KEY")
    return {"Authorization": f"Token {key}"} if key else {}


def fs_item(s):
    lic = s["license"]
    return {"id": str(s["id"]), "title": s["name"], "seconds": s["duration"],
            "license": lic, "url": s["previews"]["preview-hq-mp3"], "ext": "mp3",
            "credit": f'"{s["name"]}" by {s["username"]} (Freesound), {lic}',
            "page": f'https://freesound.org/s/{s["id"]}/'}


def ov_item(r):
    return {"id": r["id"], "title": r.get("title") or "untitled",
            "seconds": (r.get("duration") or 0) / 1000,
            "license": f'{r["license"]} {r.get("license_version") or ""}'.strip(),
            "url": r["url"], "ext": r.get("filetype"),
            "credit": r.get("attribution") or r.get("title"),
            "page": r.get("foreign_landing_url")}


def ov_headers():
    token = os.environ.get("OPENVERSE_TOKEN")
    return {"Authorization": f"Bearer {token}"} if token else {}


def commons(params):
    q = urllib.parse.urlencode({
        "action": "query", "format": "json", "formatversion": 2, "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata", **params})
    pages = get_json(f"{COMMONS}?{q}").get("query", {}).get("pages", [])
    items = []
    for p in sorted(pages, key=lambda p: p.get("index", 0)):
        if not p.get("imageinfo"):
            continue
        info = p["imageinfo"][0]
        meta = {k: html.unescape(re.sub(r"<[^>]+>", "", str(v["value"]))).strip()
                for k, v in info.get("extmetadata", {}).items()}
        lic = meta.get("LicenseShortName", "")
        if not re.match(r"(cc0|public domain|pd\b)", lic, re.I):
            continue
        name, _, ext = p["title"].removeprefix("File:").rpartition(".")
        items.append({"id": str(p["pageid"]), "title": name, "seconds": info.get("duration") or 0,
                      "license": lic, "url": info["url"], "ext": ext,
                      "credit": f'"{name}" by {meta.get("Artist") or "unknown"} (Wikimedia Commons), {lic}',
                      "page": info["descriptionurl"]})
    return items


def search(kind, query, source, limit):
    if source == "freesound":
        q = urllib.parse.urlencode({
            "query": query, "page_size": limit,
            "filter": 'license:"Creative Commons 0"',
            "fields": "id,name,username,license,duration,previews"})
        return [fs_item(s) for s in get_json(f"{FREESOUND}/search/text/?{q}", fs_headers())["results"]]
    if source == "commons":
        words = query + {"sfx": " filetype:audio", "music": " music filetype:audio",
                         "images": " filetype:bitmap"}[kind]
        return commons({"generator": "search", "gsrsearch": words, "gsrnamespace": 6, "gsrlimit": limit})
    params = {"q": query, "page_size": limit, "license": "cc0,pdm"}
    if kind == "sfx":
        params["source"] = "freesound"  # its clips are often missing a category
    elif kind == "music":
        params["category"] = "music"
    path = "images" if kind == "images" else "audio"
    return [ov_item(r) for r in get_json(f"{OPENVERSE}/{path}/?{urllib.parse.urlencode(params)}", ov_headers())["results"]]


def get(kind, ident, source):
    if source == "freesound":
        item = fs_item(get_json(f"{FREESOUND}/sounds/{urllib.parse.quote(ident)}/", fs_headers()))
    elif source == "commons":
        found = commons({"pageids": ident})
        if not found:
            sys.exit(f"No freely licensed Commons file with ID {ident}")
        item = found[0]
    else:
        path = "images" if kind == "images" else "audio"
        item = ov_item(get_json(f"{OPENVERSE}/{path}/{urllib.parse.quote(ident)}/", ov_headers()))
    if not re.search(r"cc0|zero|publicdomain|public domain|pdm|\bpd\b", item["license"], re.I):
        sys.exit(f"Not downloaded: licence is {item['license']}, not CC0 / public domain")
    slug = re.sub(r"[^a-z0-9]+", "-", item["title"].lower()).strip("-")[:50] or "untitled"
    with fetch(item["url"]) as r:
        ctype = r.headers.get_content_type()
        if ctype.startswith("text/"):
            sys.exit(f"Expected a media file but got {ctype} from {item['url']}")
        ext = re.sub(r"[^a-z0-9]", "", (item["ext"] or ctype.split("/")[-1]).lower())
        dest = ASSETS / FOLDERS[kind] / f"{slug}-{item['id'][:8]}.{ext}"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(r.read())
    credits = ASSETS / "CREDITS.md"
    if not credits.exists():
        credits.write_text("# Sources\n\nWhere each file came from. All are CC0 / public domain, so credit is optional.\n\n")
    line = f"- `{dest.relative_to(ASSETS)}`: {' '.join(item['credit'].split())} - {item['page']}\n"
    if line not in credits.read_text():
        with credits.open("a") as f:
            f.write(line)
    print(dest)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=["search", "get"])
    p.add_argument("kind", choices=FOLDERS)
    p.add_argument("text", help="search words, or the ID to download")
    p.add_argument("--source", choices=["freesound", "openverse", "commons"],
                   help="default: freesound (images: openverse)")
    p.add_argument("--limit", type=int, default=10, help="1-20")
    a = p.parse_args()
    a.source = a.source or ("openverse" if a.kind == "images" else "freesound")
    if a.source == "freesound" and a.kind == "images":
        p.error("Freesound has sounds only")
    if a.action == "get":
        return get(a.kind, a.text, a.source)
    items = search(a.kind, a.text, a.source, max(1, min(a.limit, 20)))
    for i in items:
        length = f"{i['seconds']:6.1f}s  " if i["seconds"] else ""
        print(f"{i['id']}  {length}{i['license']:<12}  {i['title']}")
    if not items:
        print("No results. Try simpler words.")


if __name__ == "__main__":
    main()
