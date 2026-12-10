"""
Web Scraper Tools — AGY-compatible tool functions
Scrapes AI/tech news from multiple sources
"""
import asyncio
import logging
import re
import time
from datetime import datetime, timedelta
from typing import Any
import aiohttp
import feedparser
import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}

# ─── RSS Feed Sources ────────────────────────────────────────────────────────

RSS_FEEDS = {
    "techcrunch_ai": "https://techcrunch.com/category/artificial-intelligence/feed/",
    "the_verge_ai": "https://www.theverge.com/ai-artificial-intelligence/rss/index.xml",
    "venturebeat_ai": "https://venturebeat.com/ai/feed/",
    "wired_ai": "https://www.wired.com/feed/tag/ai/rss",
    "ars_technica": "https://feeds.arstechnica.com/arstechnica/technology-lab",
    "mit_tech_review": "https://www.technologyreview.com/feed/",
    "hackernews": "https://hnrss.org/frontpage?q=AI+artificial+intelligence",
}


def scrape_rss_feeds(max_articles_per_source: int = 5) -> list[dict]:
    """Scrape AI news from multiple RSS feeds. Returns list of article dicts."""
    articles = []
    for source_name, url in RSS_FEEDS.items():
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:max_articles_per_source]:
                published = entry.get("published", "")
                summary = entry.get("summary", entry.get("description", ""))
                # Strip HTML tags from summary
                clean_summary = BeautifulSoup(summary, "html.parser").get_text()[:500]
                articles.append({
                    "title": entry.get("title", ""),
                    "url": entry.get("link", ""),
                    "source": source_name,
                    "published": published,
                    "summary": clean_summary,
                    "tags": [t.get("term", "") for t in entry.get("tags", [])],
                })
        except Exception as e:
            logger.warning(f"RSS fetch failed for {source_name}: {e}")
    logger.info(f"Scraped {len(articles)} articles from RSS feeds")
    return articles


def scrape_reddit_hot_posts(subreddits: list[str] | None = None) -> list[dict]:
    """Fetch hot posts from AI-related subreddits via Reddit JSON API."""
    if subreddits is None:
        subreddits = ["artificial", "MachineLearning", "OpenAI", "LocalLLaMA", "programming"]
    posts = []
    for sub in subreddits:
        url = f"https://www.reddit.com/r/{sub}/hot.json?limit=10"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=10)
            data = resp.json()
            for child in data.get("data", {}).get("children", []):
                post = child.get("data", {})
                if post.get("score", 0) < 50:
                    continue
                posts.append({
                    "title": post.get("title", ""),
                    "url": f"https://reddit.com{post.get('permalink', '')}",
                    "source": f"reddit_{sub}",
                    "score": post.get("score", 0),
                    "num_comments": post.get("num_comments", 0),
                    "summary": post.get("selftext", "")[:300],
                    "flair": post.get("link_flair_text", ""),
                    "published": datetime.utcfromtimestamp(
                        post.get("created_utc", time.time())
                    ).isoformat(),
                })
        except Exception as e:
            logger.warning(f"Reddit fetch failed for r/{sub}: {e}")
    logger.info(f"Scraped {len(posts)} Reddit posts")
    return posts


def scrape_product_hunt_ai() -> list[dict]:
    """Scrape today's trending AI products from Product Hunt."""
    products = []
    try:
        url = "https://www.producthunt.com/topics/artificial-intelligence"
        resp = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(resp.text, "html.parser")
        items = soup.select("[data-test='post-item']")[:5]
        for item in items:
            name_el = item.select_one("h3, [class*='name']")
            desc_el = item.select_one("p, [class*='tagline']")
            products.append({
                "title": name_el.get_text(strip=True) if name_el else "Unknown Product",
                "summary": desc_el.get_text(strip=True) if desc_el else "",
                "source": "product_hunt",
                "published": datetime.utcnow().isoformat(),
                "url": url,
            })
    except Exception as e:
        logger.warning(f"Product Hunt scrape failed: {e}")
    return products


def get_google_trends_topics(keywords: list[str] | None = None) -> list[dict]:
    """Get trending score for AI keywords using pytrends."""
    trends_data = []
    try:
        from pytrends.request import TrendReq
        pytrends = TrendReq(hl="en-US", tz=330)  # IST timezone
        if keywords is None:
            keywords = ["AI tools", "ChatGPT", "Claude AI", "Gemini AI", "open source AI"]

        # Batch keywords in groups of 5 (pytrends limit)
        for i in range(0, len(keywords), 5):
            batch = keywords[i:i+5]
            pytrends.build_payload(batch, timeframe="now 1-d", geo="", gprop="youtube")
            data = pytrends.interest_over_time()
            if not data.empty:
                for kw in batch:
                    if kw in data.columns:
                        avg_score = int(data[kw].mean())
                        trends_data.append({
                            "keyword": kw,
                            "trend_score": avg_score,
                            "source": "google_trends_youtube",
                        })
    except Exception as e:
        logger.warning(f"Google Trends fetch failed: {e}")
        # Return mock trend data as fallback
        keywords = keywords or ["AI tools", "ChatGPT", "open source AI"]
        trends_data = [
            {"keyword": kw, "trend_score": 50, "source": "google_trends_mock"}
            for kw in keywords
        ]
    return trends_data


def get_youtube_trending_ai() -> list[dict]:
    """Scrape YouTube trending page for AI-related videos."""
    videos = []
    try:
        url = "https://www.youtube.com/results?search_query=AI+news+today&sp=CAISAhAB"
        resp = requests.get(url, headers=HEADERS, timeout=15)
        # Extract video data from ytInitialData script
        match = re.search(r"var ytInitialData = ({.*?});", resp.text, re.DOTALL)
        if match:
            import json
            data = json.loads(match.group(1))
            # Navigate the deeply nested YouTube data structure
            contents = (
                data.get("contents", {})
                .get("twoColumnSearchResultsRenderer", {})
                .get("primaryContents", {})
                .get("sectionListRenderer", {})
                .get("contents", [{}])[0]
                .get("itemSectionRenderer", {})
                .get("contents", [])
            )
            for item in contents[:8]:
                vid = item.get("videoRenderer", {})
                if not vid:
                    continue
                title = "".join(
                    r.get("text", "") for r in
                    vid.get("title", {}).get("runs", [])
                )
                views = vid.get("viewCountText", {}).get("simpleText", "0 views")
                videos.append({
                    "title": title,
                    "views": views,
                    "source": "youtube_trending",
                    "url": f"https://youtube.com/watch?v={vid.get('videoId', '')}",
                    "published": datetime.utcnow().isoformat(),
                })
    except Exception as e:
        logger.warning(f"YouTube trending scrape failed: {e}")
    logger.info(f"Found {len(videos)} trending YouTube AI videos")
    return videos


def gather_all_news() -> dict[str, list]:
    """
    Master function to gather all AI/tech news from all sources.
    Returns dict of categorized articles.
    AGY Tool: Call this to start the research pipeline.
    """
    logger.info("Starting comprehensive AI news research...")
    return {
        "rss_articles": scrape_rss_feeds(),
        "reddit_posts": scrape_reddit_hot_posts(),
        "product_hunt": scrape_product_hunt_ai(),
        "youtube_trending": get_youtube_trending_ai(),
        "google_trends": get_google_trends_topics(),
        "gathered_at": datetime.utcnow().isoformat(),
    }
