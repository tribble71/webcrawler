# Website Crawl Exporter

## Why

This project crawls a public website and saves the extracted page content locally.
It is useful for creating an offline, searchable snapshot of documentation or
other web content.

Only crawl websites that you are allowed to access. Respect the website owner's
robots rules, terms, rate limits, and applicable copyright and privacy rules.

## What

[deep_crawl.py](deep_crawl.py) accepts an HTTP or HTTPS URL and performs a
breadth-first crawl to a maximum depth of two. It follows links only when their
hostname exactly matches the starting hostname (subdomains are excluded). For
every page, it saves:

- Markdown when text extraction succeeds
- HTML when Markdown is unavailable
- A text placeholder when no content is extracted
- A `manifest.json` file describing the saved pages
- An `index.md` file linking to the saved pages

Files are saved under `crawled/<hostname>` in the project directory. For example:

- First crawl of `https://example.com`: `crawled/example.com/`
- Repeated crawl: `crawled/example.com-2/`
- Next repeated crawl: `crawled/example.com-3/`

This numbering prevents a later crawl from overwriting a previous crawl.

Page filenames include the crawl depth, a URL-path slug, and a short URL hash.

## Creating a Virtual Environment

From the project directory, create a virtual environment with the Python that
you want to use:

```bash
python3 -m venv .venv
```

Activate it:

```bash
source .venv/bin/activate
```

On Windows PowerShell, activate it with:

```powershell
.venv\Scripts\Activate.ps1
```

Install the project requirements:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Crawl4AI may also need its browser runtime:

```bash
crawl4ai-setup
```

Run this command while the virtual environment is active, so its browser
runtime is available to the same Python environment that runs the crawler.

Deactivate the environment when finished:

```bash
deactivate
```

## How

Run the crawler with a complete URL:

```bash
.venv/bin/python deep_crawl.py https://www.example.com
```

Alternatively, activate the virtual environment and run:

```bash
python deep_crawl.py https://www.example.com
```

To view command-line help:

```bash
.venv/bin/python deep_crawl.py --help
```

The script creates a new hostname directory automatically if the previous
directory already exists. Inspect the resulting `index.md` to browse the
saved pages, or use `manifest.json` for URL, depth, format, and filename data.

## Requirements

The direct runtime dependency is recorded in [requirements.txt](requirements.txt):

- Python 3
- Crawl4AI 0.9.6
