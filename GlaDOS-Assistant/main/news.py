# -*- coding: utf-8 -*-
"""
News module - newsapi.org (replaces SerpApi).
"""

import config
import requests

NEWSAPI_KEY = config.get("NEWSAPI_KEY")
BASE_URL = "https://newsapi.org/v2/everything"


def fetch_news(topic_query, n=3):
    params = {
        "q": topic_query,
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": n,
        "apiKey": NEWSAPI_KEY,
    }
    r = requests.get(BASE_URL, params=params, timeout=10)
    r.raise_for_status()
    data = r.json()

    if data.get("status") != "ok":
        raise RuntimeError(f"NewsAPI error: {data}")

    articles = data.get("articles", [])[:n]
    return [
        {
            "title": a.get("title", ""),
            "source": (a.get("source") or {}).get("name", "Unknown Source"),
        }
        for a in articles
    ]


def get_news_summary(topics=None, n=3):
    """Returns a dict: {topic_label: [ {title, source}, ... ]}
    No links included - not needed for spoken output, avoids feeding URLs to AI."""
    topics = topics or {
        "Political": "US politics",
        "Technology": "technology",
        "Nuclear Power": "nuclear power",
    }
    return {label: fetch_news(query, n) for label, query in topics.items()}