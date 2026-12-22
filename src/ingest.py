"""Download a small sample of public Prozorro tenders."""

import argparse
import json
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin
from urllib.request import Request, urlopen


API_URL = "https://public-api.prozorro.gov.ua/api/2.5/tenders"


def get_json(url):
    """Download JSON and retry temporary API errors a few times."""
    for attempt in range(3):
        try:
            request = Request(url, headers={"User-Agent": "Bid-Rigging-Radar/1.0"})
            with urlopen(request, timeout=30) as response:
                return json.load(response)
        except (HTTPError, URLError, TimeoutError) as error:
            if attempt == 2:
                raise RuntimeError(f"Could not download {url}: {error}") from error
            time.sleep(attempt + 1)


def bidder_ids(tender):
    """Get bidder company IDs from the tender's bid records."""
    ids = set()
    for bid in tender.get("bids", []):
        tenderers = bid.get("tenderers", [])
        if isinstance(bid.get("tenderer"), dict):
            tenderers = [bid["tenderer"]]
        for tenderer in tenderers:
            identifier = tenderer.get("identifier", {})
            company_id = identifier.get("id")
            if company_id:
                ids.add(company_id)
    return sorted(ids)


def download_tenders(limit):
    """Follow API pages and download up to limit tender records."""
    next_url = API_URL + "?limit=100"
    saved = []
    checked = 0

    while next_url and len(saved) < limit and checked < limit * 20:
        page = get_json(next_url)
        for item in page.get("data", []):
            tender_id = item.get("id")
            if not tender_id:
                continue

            detail = get_json(urljoin(API_URL + "/", tender_id))
            tender = detail.get("data", detail)
            checked += 1
            ids = bidder_ids(tender)
            if ids:
                saved.append({"tender_id": tender_id, "bidder_ids": ids})
            if len(saved) >= limit:
                break

        next_page = page.get("next_page", {})
        next_uri = next_page.get("uri")
        next_url = urljoin(API_URL, next_uri) if next_uri else None

    Path("data/tenders.json").write_text(
        json.dumps(saved, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return saved


def main():
    parser = argparse.ArgumentParser(description="Download Prozorro tender data")
    parser.add_argument("--limit", type=int, default=50, help="number of tenders to download")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be at least 1")

    tenders = download_tenders(args.limit)
    print(f"Downloaded {len(tenders)} tenders to data/tenders.json")


if __name__ == "__main__":
    main()
