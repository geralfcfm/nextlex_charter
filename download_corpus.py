"""
download_corpus.py — Download and prepare the legal document corpus.

Downloads three publicly available legal documents:
  1. GDPR (General Data Protection Regulation) — EU regulation, well-structured
     articles and sections, source: EUR-Lex (official EU law repository)
  2. CCPA (California Consumer Privacy Act) — US state privacy law, similar domain
     to GDPR enabling conflicting_sources test cases, source: California DOJ
  3. Apache License 2.0 — contract-style document with clear section structure,
     source: Apache Software Foundation

Corpus design rationale:
  - GDPR and CCPA overlap in domain (data subject rights, erasure) but differ in
    jurisdiction and conditions — this deliberately enables conflicting_sources
    failure mode tests.
  - Apache License provides a contract-style document for variety.
  - All three have clear hierarchical structure (Articles/Sections/Paragraphs)
    that maps well to the hierarchical chunking strategy.

Outputs:
  documents/gdpr.txt
  documents/ccpa.txt
  documents/apache_license.txt
  documents/manifest.json  — metadata (document_id, title, date, source_url)
"""

import json
import logging
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger(__name__)

DOCS_DIR = Path("documents")
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; NextlexResearchBot/1.0; "
        "legal-research-prototype)"
    )
}
REQUEST_TIMEOUT = 30
RETRY_DELAY = 2


CORPUS = [
    {
        "document_id": "gdpr",
        "title": "General Data Protection Regulation (EU) 2016/679",
        "date": "2018-05-25",
        "source_url": "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32016R0679",
        "output_file": "gdpr.txt",
        "fetch_mode": "html",
        "content_selector": "div.eli-main-title, div#text",
        "fallback_url": "https://gdpr-info.eu/",
    },
    {
        "document_id": "ccpa",
        "title": "California Consumer Privacy Act (Civil Code §1798.100–1798.199)",
        "date": "2020-01-01",
        "source_url": (
            "https://leginfo.legislature.ca.gov/faces/codes_displayText.xhtml"
            "?division=3.&part=4.&lawCode=CIV&title=1.81.5"
        ),
        "output_file": "ccpa.txt",
        "fetch_mode": "html",
        "content_selector": "div.enchanced_display_window",
    },
    {
        "document_id": "apache_license",
        "title": "Apache License, Version 2.0",
        "date": "2004-01-01",
        "source_url": "https://www.apache.org/licenses/LICENSE-2.0.txt",
        "output_file": "apache_license.txt",
        "fetch_mode": "text",
    },
]


def fetch_with_retry(url: str, retries: int = 3) -> requests.Response:
    """Fetch URL with retries and exponential backoff."""
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            if attempt == retries:
                raise
            wait = RETRY_DELAY * attempt
            log.warning(f"Attempt {attempt} failed ({e}). Retrying in {wait}s...")
            time.sleep(wait)


def fetch_text(url: str) -> str:
    """Fetch plain text content from URL."""
    log.info(f"Fetching text from: {url}")
    response = fetch_with_retry(url)
    return response.text


def fetch_html_text(url: str, content_selector: str) -> str:
    """
    Fetch HTML page and extract readable text from the main content area.
    Uses CSS selector to target the relevant content block.
    Falls back to full body text if selector yields nothing.
    """
    log.info(f"Fetching HTML from: {url}")
    response = fetch_with_retry(url)
    soup = BeautifulSoup(response.text, "html.parser")

    # Remove script, style, and nav elements
    for tag in soup(["script", "style", "nav", "header", "footer"]):
        tag.decompose()

    # Try targeted selector first
    content = soup.select(content_selector)
    if content:
        text = "\n\n".join(block.get_text(separator="\n", strip=True) for block in content)
    else:
        log.warning(f"Selector '{content_selector}' matched nothing — using body text")
        body = soup.find("body")
        text = body.get_text(separator="\n", strip=True) if body else soup.get_text()

    return _clean_text(text)


def _clean_text(text: str) -> str:
    """Normalize whitespace while preserving paragraph structure."""
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped:
            lines.append(stripped)
        elif lines and lines[-1] != "":
            lines.append("")  # preserve paragraph breaks
    return "\n".join(lines).strip()


def add_document_header(text: str, doc: dict) -> str:
    """
    Prepend a structured header to the document text.
    This metadata is available to the chunker and ingestor.
    """
    header = (
        f"DOCUMENT: {doc['title']}\n"
        f"DOCUMENT_ID: {doc['document_id']}\n"
        f"DATE: {doc['date']}\n"
        f"SOURCE: {doc['source_url']}\n"
        f"{'=' * 60}\n\n"
    )
    return header + text


def download_document(doc: dict) -> bool:
    """
    Download a single document and save to documents directory.
    Returns True on success, False on failure.
    """
    output_path = DOCS_DIR / doc["output_file"]

    if output_path.exists():
        log.info(f"Already downloaded: {output_path} — skipping")
        return True

    try:
        if doc["fetch_mode"] == "text":
            text = fetch_text(doc["source_url"])
        else:
            text = fetch_html_text(
                doc["source_url"],
                doc.get("content_selector", "body"),
            )

        if not text or len(text.strip()) < 500:
            raise ValueError(
                f"Downloaded content is too short ({len(text)} chars) — "
                f"fetch likely failed or hit a bot-protection page"
            )

        text = add_document_header(text, doc)
        output_path.write_text(text, encoding="utf-8")
        log.info(f"Saved: {output_path} ({len(text):,} chars)")
        return True

    except Exception as e:
        log.error(f"Failed to download {doc['document_id']}: {e}")
        return False


def write_manifest(corpus: list[dict], results: dict) -> None:
    """
    Write manifest.json with metadata for all successfully downloaded documents.
    Ingest.py reads this to attach document_date and title to chunk metadata.
    """
    manifest = [
        {
            "document_id": doc["document_id"],
            "title": doc["title"],
            "date": doc["date"],
            "source_url": doc["source_url"],
            "file": doc["output_file"],
        }
        for doc in corpus
        if results.get(doc["document_id"])
    ]

    manifest_path = DOCS_DIR / "manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)

    log.info(f"Manifest written: {manifest_path} ({len(manifest)} documents)")


def main() -> None:
    DOCS_DIR.mkdir(exist_ok=True)

    log.info(f"Downloading {len(CORPUS)} legal documents to {DOCS_DIR}/")
    results = {}

    for doc in CORPUS:
        log.info(f"\n--- {doc['title']} ---")
        success = download_document(doc)
        results[doc["document_id"]] = success
        if success and doc != CORPUS[-1]:
            time.sleep(1)  # polite delay between requests

    write_manifest(CORPUS, results)

    successful = sum(results.values())
    failed = [doc_id for doc_id, ok in results.items() if not ok]

    log.info(f"\nCorpus download complete: {successful}/{len(CORPUS)} documents")

    if failed:
        log.warning(f"Failed documents: {failed}")
        log.warning(
            "Some documents failed to download. This may be due to bot-protection "
            "on the source website. You can manually download these documents and "
            "place them as .txt or .pdf files in the documents/ directory, then "
            "update manifest.json with their metadata."
        )

    if successful == 0:
        raise RuntimeError("No documents downloaded. Cannot proceed with ingestion.")

    log.info(f"\nNext step: python ingest.py --docs {DOCS_DIR}")


if __name__ == "__main__":
    main()
