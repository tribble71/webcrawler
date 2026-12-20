import asyncio
import argparse
import hashlib
import json
import re
from collections.abc import Mapping
from pathlib import Path
from urllib.parse import unquote, urlparse

from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
from crawl4ai.deep_crawling import BFSDeepCrawlStrategy
from crawl4ai.content_scraping_strategy import LXMLWebScrapingStrategy
from crawl4ai.deep_crawling.filters import FilterChain, URLFilter


PROJECT_DIR = Path(__file__).resolve().parent
CRAWLED_DIR = PROJECT_DIR / "crawled"


class ExactHostnameFilter(URLFilter):
    def __init__(self, hostname: str):
        super().__init__()
        self.hostname = hostname.rstrip(".").casefold()

    def apply(self, url: str) -> bool:
        try:
            hostname = urlparse(url).hostname
        except ValueError:
            hostname = None

        matches = (
            hostname is not None
            and hostname.rstrip(".").casefold() == self.hostname
        )
        self._update_stats(matches)
        return matches


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Deep crawl a website and save its pages.")
    parser.add_argument("url", help="Website URL to crawl, for example https://example.com")
    return parser.parse_args()


def get_hostname(url: str) -> str:
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname
    except ValueError as exc:
        raise ValueError(
            "URL must be a valid HTTP or HTTPS URL with a hostname"
        ) from exc

    if parsed.scheme.lower() not in {"http", "https"} or not hostname:
        raise ValueError("URL must be a valid HTTP or HTTPS URL with a hostname")

    return hostname


def output_directory(url: str) -> Path:
    hostname = get_hostname(url)
    safe_hostname = re.sub(r"[^A-Za-z0-9.-]+", "-", hostname).strip(".-").lower()
    if not safe_hostname:
        raise ValueError("Could not derive a directory name from the URL")

    base_directory = CRAWLED_DIR / safe_hostname
    if not base_directory.exists():
        return base_directory

    number = 2
    while True:
        numbered_directory = CRAWLED_DIR / f"{safe_hostname}-{number}"
        if not numbered_directory.exists():
            return numbered_directory
        number += 1


def page_filename(url: str, depth: int) -> str:
    parsed = urlparse(url)
    path = unquote(parsed.path).strip("/") or "index"
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", path).strip("-")
    slug = slug[-80:] or "page"
    url_hash = hashlib.sha256(url.encode("utf-8")).hexdigest()[:10]
    return f"{depth:02d}-{slug}-{url_hash}"


def get_markdown(result) -> str:
    markdown = getattr(result, "markdown", None)
    if markdown is None:
        return ""
    raw_markdown = getattr(markdown, "raw_markdown", None)
    return raw_markdown if raw_markdown is not None else str(markdown)


def get_depth(result) -> int:
    metadata = getattr(result, "metadata", None)
    if isinstance(metadata, Mapping):
        return metadata.get("depth", 0)
    return 0


async def main(url: str):
    output_dir = output_directory(url)
    output_dir.mkdir(parents=True, exist_ok=True)
    hostname = get_hostname(url)

    # Configure a 2-level deep crawl
    config = CrawlerRunConfig(
        deep_crawl_strategy=BFSDeepCrawlStrategy(
            max_depth=2,
            include_external=False,
            filter_chain=FilterChain([ExactHostnameFilter(hostname)]),
        ),
        scraping_strategy=LXMLWebScrapingStrategy(),
        verbose=True
    )

    async with AsyncWebCrawler() as crawler:
        results = await crawler.arun(url, config=config)

        print(f"Crawled {len(results)} pages in total")

        manifest = []

        for result in results:
            url = result.url
            depth = get_depth(result)
            stem = page_filename(url, depth)
            markdown = get_markdown(result)
            html = getattr(result, "html", None)

            if markdown:
                file_path = output_dir / f"{stem}.md"
                file_path.write_text(
                    f"# Source\n\n- URL: {url}\n- Depth: {depth}\n\n"
                    f"{markdown}",
                    encoding="utf-8",
                )
                stored_format = "markdown"
            elif html:
                file_path = output_dir / f"{stem}.html"
                file_path.write_text(html, encoding="utf-8")
                stored_format = "html"
            else:
                file_path = output_dir / f"{stem}.txt"
                file_path.write_text(
                    f"URL: {url}\nDepth: {depth}\nNo page content was extracted.",
                    encoding="utf-8",
                )
                stored_format = "none"

            manifest.append({
                "url": url,
                "depth": depth,
                "success": getattr(result, "success", False),
                "format": stored_format,
                "file": file_path.name,
            })
            print(f"Saved: {file_path}")

        manifest_path = output_dir / "manifest.json"
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        index_path = output_dir / "index.md"
        index_lines = [
            "# Crawled pages",
            "",
            f"Total pages: {len(manifest)}",
            "",
        ]
        index_lines.extend(
            f"- [{item['url']}](./{item['file']}) - depth {item['depth']} "
            f"- {item['format']}"
            for item in manifest
        )
        index_path.write_text("\n".join(index_lines), encoding="utf-8")

        print(f"Saved manifest: {manifest_path}")
        print(f"Saved index: {index_path}")

if __name__ == "__main__":
    args = parse_args()
    asyncio.run(main(args.url))
