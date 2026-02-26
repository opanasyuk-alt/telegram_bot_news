#!/usr/bin/env python3
"""
Fetch latest exclusive news (eksklyuzivy) from metaratings.ru via GraphQL.
Section: https://metaratings.ru/news/eksklyuzivy/
Output: plain text (title + link per line), no JSON.
Usage: python3 fetch_news.py [--count N]
"""

import argparse
import json
import sys
import urllib.request

GRAPHQL_URL = "https://metaratings.ru/graphql"
BASE_URL = "https://metaratings.ru"

QUERY_LIST = """
query NewsList($first: Int!, $page: Int!, $exclusive: Boolean, $orderBy: [QueryNewsOrderByOrderByClause!]) {
  news(first: $first, page: $page, exclusive: $exclusive, orderBy: $orderBy) {
    data {
      name
      url
      publication_date
    }
  }
}
"""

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


def _graphql(variables: dict, query: str = QUERY_LAST_N) -> list[dict]:
    payload = {
        "query": query.strip(),
        "variables": {
            "first": 50,
            "exclusive": True,
            "orderBy": [{"column": "PUBLICATION_DATE", "order": "DESC"}],
            **variables,
        },
    }
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 (compatible; metaratings-news-fetcher)",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.load(resp)
    err = data.get("errors")
    if err:
        raise RuntimeError("GraphQL errors: " + json.dumps(err))
    return data.get("data", {}).get("news", {}).get("data") or []


def fetch_news(count: int) -> list[dict]:
    variables = {"first": count}
    return _graphql(variables, QUERY_LAST_N)


def fetch_news_by_date(date_str: str) -> list[dict]:
    """Fetch all exclusives for a calendar day (YYYY-MM-DD). Paginates until past that date."""
    all_items = []
    page = 1
    per_page = 50
    while True:
        variables = {"first": per_page, "page": page}
        items = _graphql(variables, QUERY_LIST)
        if not items:
            break
        for it in items:
            pd = (it.get("publication_date") or "")[:10]
            if pd == date_str:
                all_items.append(it)
            elif pd < date_str:
                return all_items
        page += 1
        if len(items) < per_page:
            break
    return all_items


def main():
    parser = argparse.ArgumentParser(
        description="Fetch latest Metaratings exclusive news (eksklyuzivy) — title + link."
    )
    parser.add_argument(
        "-n",
        "--count",
        type=int,
        default=10,
        metavar="N",
        help="Number of news items (default: 10)",
    )
    args = parser.parse_args()
    if args.count < 1 or args.count > 100:
        print("Error: --count must be between 1 and 100", file=sys.stderr)
        sys.exit(1)
    try:
        items = fetch_news(args.count)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    for item in items:
        title = item.get("name") or ""
        path = (item.get("url") or "").strip()
        link = BASE_URL + path if path.startswith("/") else path
        print(title)
        print(link)


if __name__ == "__main__":
    main()
