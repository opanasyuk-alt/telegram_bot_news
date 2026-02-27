#!/usr/bin/env python3
"""
Проверка RSS-лент metaratings.by как альтернатива GraphQL.
URL: /rss/google/ и /rss/google/news-eksklyuzivy/
"""

import urllib.request
import xml.etree.ElementTree as ET

RSS_URLS = [
    ("general", "https://metaratings.by/rss/google/"),
    ("eksklyuzivy", "https://metaratings.by/rss/google/news-eksklyuzivy/"),
]

# RSS/Atom namespaces often used
NS = {
    "rss": "http://purl.org/rss/1.0/",
    "dc": "http://purl.org/dc/elements/1.1/",
    "content": "http://purl.org/rss/1.0/modules/content/",
    "atom": "http://www.w3.org/2005/Atom",
    "media": "http://search.yahoo.com/mrss/",
}


def fetch_rss(name: str, url: str) -> dict:
    result = {"name": name, "url": url, "ok": False, "status": None, "content_type": None, "items": [], "error": None, "raw_preview": None}
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; metaratings-news-fetcher)"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            result["status"] = resp.status
            result["content_type"] = resp.headers.get("Content-Type", "")
            raw = resp.read().decode("utf-8", errors="replace")
    except Exception as e:
        result["error"] = str(e)
        return result

    if result["status"] != 200:
        result["error"] = f"HTTP {result['status']}"
        return result

    result["raw_preview"] = raw[:500] if len(raw) > 500 else raw

    # Try to parse as XML and find items (RSS 2.0 <item> or Atom <entry>)
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as e:
        result["error"] = f"XML parse: {e}"
        return result

    # RSS 2.0: channel/item with title, link
    for item in root.findall(".//item") or root.findall(".//{http://purl.org/rss/1.0/}item"):
        title_el = item.find("title") or item.find("{http://purl.org/rss/1.0/}title")
        link_el = item.find("link") or item.find("{http://purl.org/rss/1.0/}link")
        title = (title_el.text or "").strip() if title_el is not None else ""
        link = (link_el.text or "").strip() if link_el is not None else ""
        if title or link:
            result["items"].append({"title": title[:60], "link": link[:80]})
    # Atom: entry with title, link
    if not result["items"]:
        for entry in root.findall(".//{http://www.w3.org/2005/Atom}entry") or root.findall("entry"):
            title_el = entry.find("{http://www.w3.org/2005/Atom}title") or entry.find("title")
            link_el = entry.find("{http://www.w3.org/2005/Atom}link") or entry.find("link")
            title = (title_el.text or "").strip() if title_el is not None else ""
            link = (link_el.get("href") or link_el.text or "").strip() if link_el is not None else ""
            if title or link:
                result["items"].append({"title": title[:60], "link": link[:80]})
    # Fallback: any tag named item/entry
    if not result["items"]:
        for item in root.iter():
            if item.tag.endswith("item") or item.tag.endswith("entry"):
                t = item.find(".//*[local-name()='title']")
                l = item.find(".//*[local-name()='link']")
                title = (t.text or "").strip() if t is not None else ""
                link = (l.get("href") or l.text or "").strip() if l is not None else ""
                if title or link:
                    result["items"].append({"title": title[:60], "link": link[:80]})

    result["ok"] = len(result["items"]) > 0
    if result["ok"] and not result["error"]:
        result["error"] = None
    return result


def main():
    print("Checking metaratings.by RSS feeds...\n")
    for name, url in RSS_URLS:
        r = fetch_rss(name, url)
        status = "OK" if r["ok"] else "FAIL"
        print(f"[{status}] {r['name']}: {r['url']}")
        print(f"       HTTP: {r['status']}, Content-Type: {r['content_type']}, items: {len(r['items'])}")
        if r.get("error"):
            print(f"       error: {r['error']}")
        if r.get("raw_preview"):
            print(f"       body start: {r['raw_preview'][:200].replace(chr(10), ' ')}...")
        for i, it in enumerate(r["items"][:3]):
            print(f"       item {i+1}: title={it['title']!r} link={it['link']!r}")
        print()
    print("Done.")


if __name__ == "__main__":
    main()
