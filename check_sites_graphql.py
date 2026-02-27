#!/usr/bin/env python3
"""
Проверка пункта 1 MULTI-SITE-PLAN: есть ли GraphQL на каждом подсайте и совпадает ли схема.
Запрос — тот же, что в fetch_news.py (последние N эксклюзивов).
Запуск: python3 check_sites_graphql.py
"""

import json
import urllib.request
import urllib.error

QUERY_LAST_N = """
query NewsList($first: Int!, $exclusive: Boolean, $orderBy: [QueryNewsOrderByOrderByClause!]) {
  news(first: $first, exclusive: $exclusive, orderBy: $orderBy) {
    data {
      id
      name
      url
    }
  }
}
"""

SITES = [
    ("ru", "https://metaratings.ru"),
    ("by", "https://metaratings.by"),
    ("mma", "https://mma.metaratings.ru"),
    ("cybersport", "https://cybersport.metaratings.ru"),
    ("kz", "https://meta-ratings.kz"),
]


def check_site(site_id: str, base_url: str) -> dict:
    graphql_url = base_url.rstrip("/") + "/graphql"
    payload = {
        "query": QUERY_LAST_N.strip(),
        "variables": {
            "first": 3,
            "exclusive": True,
            "orderBy": [{"column": "PUBLICATION_DATE", "order": "DESC"}],
        },
    }
    result = {
        "site_id": site_id,
        "base_url": base_url,
        "graphql_url": graphql_url,
        "ok": False,
        "http_status": None,
        "has_data": False,
        "has_errors": False,
        "errors_preview": None,
        "items_count": 0,
        "first_item": None,
        "message": None,
    }
    req = urllib.request.Request(
        graphql_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 (compatible; metaratings-news-fetcher)",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            result["http_status"] = resp.status
            raw = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        result["http_status"] = e.code
        try:
            raw = e.read().decode("utf-8", errors="replace")
        except Exception:
            raw = ""
        result["message"] = f"HTTP {e.code}"
    except urllib.error.URLError as e:
        result["message"] = f"URL error: {e.reason}"
        return result
    except Exception as e:
        result["message"] = str(e)
        return result

    try:
        data = json.loads(raw)
    except Exception as e:
        result["message"] = f"JSON decode: {e}. Body: {raw[:200]}"
        return result

    errors = data.get("errors")
    result["has_errors"] = bool(errors)
    if errors:
        result["errors_preview"] = json.dumps(errors[:2], ensure_ascii=False)[:300]

    news_data = data.get("data", {}).get("news", {}).get("data")
    if news_data is not None:
        result["has_data"] = True
        result["items_count"] = len(news_data)
        if news_data:
            first = news_data[0]
            result["first_item"] = {
                "id": first.get("id"),
                "name": (first.get("name") or "")[:50],
                "url": (first.get("url") or "")[:60],
            }
        result["ok"] = not result["has_errors"]
    else:
        result["message"] = result["message"] or "No data.news.data in response"

    return result


def main():
    print("Checking GraphQL (exclusive news) for each subdomain...\n")
    for site_id, base_url in SITES:
        r = check_site(site_id, base_url)
        status = "OK" if r["ok"] else "FAIL"
        print(f"[{status}] {site_id}: {r['graphql_url']}")
        print(f"       HTTP: {r['http_status']}, data: {r['has_data']}, errors: {r['has_errors']}, items: {r['items_count']}")
        if r.get("errors_preview"):
            print(f"       errors: {r['errors_preview']}")
        if r.get("first_item"):
            print(f"       first: id={r['first_item'].get('id')} name={r['first_item'].get('name')} url={r['first_item'].get('url')}")
        if r.get("message"):
            print(f"       message: {r['message']}")
        print()
    print("Done.")


if __name__ == "__main__":
    main()
