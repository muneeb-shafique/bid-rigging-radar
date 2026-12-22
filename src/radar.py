"""Small co-bidding red-flag pipeline for Prozorro OCDS records."""

import json
import math
import argparse
from itertools import combinations
from pathlib import Path


def load_tenders(file_name):
    """Load cleaned JSON or raw Prozorro OCDS records (JSONL/JSON)."""
    path = Path(file_name)
    with path.open(encoding="utf-8") as file:
        if path.suffix == ".jsonl":
            records = [json.loads(line) for line in file if line.strip()]
        else:
            records = json.load(file)

    if not isinstance(records, list):
        raise ValueError("Input must contain a list of tender records")

    # Prozorro stores tenderers on each bid. Awards only identify suppliers
    # who won; including them as bidders would invent incomplete bid baskets.
    tenders = []
    for record in records:
        if "bidder_ids" in record:
            bidder_ids = record["bidder_ids"]
        else:
            ids = set()
            for bid in record.get("bids", []):
                tenderers = bid.get("tenderers", [])
                tenderer = bid.get("tenderer")
                if isinstance(tenderer, dict):
                    tenderers = [tenderer]
                for bidder in tenderers:
                    company_id = bidder.get("identifier", {}).get("id")
                    if company_id:
                        ids.add(company_id)
            bidder_ids = sorted(ids)
        if bidder_ids:
            tenders.append({"tender_id": record.get("tenderID", record.get("tender_id")),
                            "bidder_ids": bidder_ids})
    return tenders


def count_pairs(tenders):
    """Count how often each pair of companies bids on the same tender."""
    pair_counts = {}
    company_counts = {}

    for tender in tenders:
        bidders = sorted(set(tender.get("bidder_ids", [])))
        for bidder in bidders:
            company_counts[bidder] = company_counts.get(bidder, 0) + 1
        for pair in combinations(bidders, 2):
            pair_counts[pair] = pair_counts.get(pair, 0) + 1

    return pair_counts, company_counts


def binomial_tail(total, probability, observed):
    """Return P(X >= observed) for a binomial variable."""
    if observed <= 0:
        return 1.0
    if probability <= 0:
        return 0.0
    if probability >= 1:
        return 1.0 if observed <= total else 0.0

    return min(1.0, sum(
        math.comb(total, count) * probability**count * (1 - probability)**(total - count)
        for count in range(observed, total + 1)
    ))


def find_red_flags(tenders, pair_counts, company_counts):
    """Apply the proposal's Bonferroni-corrected co-bid significance test."""
    tender_total = len(tenders)
    company_total = len(company_counts)
    possible_pairs = company_total * (company_total - 1) // 2
    if tender_total == 0 or possible_pairs == 0:
        return []

    threshold = 0.05 / possible_pairs
    results = []
    for (first, second), observed in pair_counts.items():
        first_rate = company_counts[first] / tender_total
        second_rate = company_counts[second] / tender_total
        chance = binomial_tail(tender_total, first_rate * second_rate, observed)
        results.append({
            "company_1": first,
            "company_2": second,
            "co_bid_count": observed,
            "p_value": chance,
            "bonferroni_threshold": threshold,
            "is_red_flag": chance <= threshold,
            "label": "Statistical red flag only",
        })

    return sorted(results, key=lambda row: (not row["is_red_flag"], row["p_value"]))


def main():
    """Read Prozorro data and write the ranked co-bid red-flag report."""
    parser = argparse.ArgumentParser(description="Analyze Prozorro co-bidding data")
    parser.add_argument("--input", default="data/raw/construction_recent/combined.jsonl",
                        help="cleaned JSON or raw Prozorro JSONL input")
    args = parser.parse_args()
    tenders = load_tenders(args.input)
    pairs, companies = count_pairs(tenders)
    report = find_red_flags(tenders, pairs, companies)

    output = Path("data/red_flags.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=2)
    flag_count = sum(row["is_red_flag"] for row in report)
    print(f"Loaded {len(tenders)} tenders with bidder data from {args.input}")
    print(f"Wrote {len(report)} co-bid pairs ({flag_count} statistical red flags) to {output}")


if __name__ == "__main__":
    main()
