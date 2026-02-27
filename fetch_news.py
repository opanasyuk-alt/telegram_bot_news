#!/usr/bin/env python3
"""
Fetch latest exclusive news (eksklyuzivy) from Metaratings sites via GraphQL.
Supports several sources (ru, mma, cyber); default source_id=ru.
Usage: python3 fetch_news.py [--count N] [--source ru|mma|cyber]
"""

import argparse
import json
import os
import sys
import urllib.request
from typing import Optional

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SOURCES_FILE = os.path.join(SCRIPT_DIR, "sources.json")
DEFAULT_SOURCE_ID = "ru"

# Defaults for backward compatibility (ru).
BASE_URL = "https://metaratings.ru"
GRAPHQL_URL = "https://metaratings.ru/graphql"


def load_sources() -> dict:
    """Load sources from sources.json. Returns dict source_id -> {id, label, base_url, graphql_url, daily_digest}."""
    if not os.path.isfile(SOURCES_FILE):
        return {
            "ru": {
                "id": "ru",
                "label": "RU",
                "base_url": BASE_URL,
                "graphql_url": GRAPHQL_URL,
                "daily_digest": True,
            }
        }
    with open(SOURCES_FILE, encoding="utf-8") as f:
        return json.load(f)


def get_source(source_id: str) -> Optional[dict]:
    """Return source config for source_id, or None if unknown."""
    sources = load_sources()
    return sources.get(source_id)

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


def _graphql(
    variables: dict,
    query: str,
    graphql_url: str,
) -> list[dict]:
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
        graphql_url,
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


def fetch_news(count: int, source_id: str = DEFAULT_SOURCE_ID) -> list[dict]:
    """Fetch latest exclusives. source_id: ru, mma, cyber (default ru)."""
    src = get_source(source_id)
    if not src:
        raise ValueError(f"Unknown source_id: {source_id}")
    url = src["graphql_url"]
    variables = {"first": count}
    return _graphql(variables, QUERY_LAST_N, url)


def fetch_news_by_date(date_str: str, source_id: str = DEFAULT_SOURCE_ID) -> list[dict]:
    """Fetch all exclusives for a calendar day (YYYY-MM-DD). Paginates until past that date."""
    src = get_source(source_id)
    if not src:
        raise ValueError(f"Unknown source_id: {source_id}")
    url = src["graphql_url"]
    all_items = []
    page = 1
    per_page = 50
    while True:
        variables = {"first": per_page, "page": page}
        items = _graphql(variables, QUERY_LIST, url)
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
    parser.add_argument(
        "--source",
        type=str,
        default=DEFAULT_SOURCE_ID,
        choices=("ru", "mma", "cyber"),
        help="Source site (default: ru)",
    )
    args = parser.parse_args()
    if args.count < 1 or args.count > 100:
        print("Error: --count must be between 1 and 100", file=sys.stderr)
        sys.exit(1)
    try:
        items = fetch_news(args.count, args.source)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    src = get_source(args.source)
    base = (src or {}).get("base_url") or BASE_URL
    for item in items:
        title = item.get("name") or ""
        path = (item.get("url") or "").strip()
        link = base + path if path.startswith("/") else path
        print(title)
        print(link)


if __name__ == "__main__":
    main()
