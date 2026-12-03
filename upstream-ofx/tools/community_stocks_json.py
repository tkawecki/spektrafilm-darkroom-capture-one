"""Write the community stocks into the panel's stocks.json (Spektrafilm C1, 2026-12-03).

stocks.json (repository root) lists the films, papers, modes and spectral methods the panel offers. Its earlier
entries are kept by hand; this tool only (re)writes the entries of the community stocks (ofx_stock_lists
COMMUNITY_FILMS / COMMUNITY_PAPERS, profiles in upstream-ofx/Resources/data-community/profiles), after every other
entry and in stock-list order, so it can be run again without changing anything else.

Each community entry has "Group": "community" (the panel lists the group after the other stocks), a label
"Community · <profile name>" and, when the profile's metadata marks it approximate (Fotufilm models it from samples,
see SOURCE.md), the suffix " · approx." and "Approximate": true. "Kind" is the profile's type: positive films are
offered in scan mode only, as the other slides.

Usage: python community_stocks_json.py [--stocks stocks.json] [--check]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ofx_stock_lists import COMMUNITY_FILMS, COMMUNITY_PAPERS, community_profile_path, is_community  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
GROUP = "community"
LABEL_PREFIX = "Community · "
APPROXIMATE_SUFFIX = " · approx."


def is_approximate(profile: dict) -> bool:
    value = profile.get("metadata", {}).get("approximate", False)
    return value is True or str(value).strip().lower() == "true"


def entry(stock: str) -> dict:
    profile = json.loads(community_profile_path(stock).read_text(encoding="utf-8"))
    info = profile["info"]
    if info["stock"] != stock or info["channel_model"] != "color":
        raise ValueError(f"{stock}: not a colour profile of that id")
    approximate = is_approximate(profile)
    item = {
        "Id": stock,
        "Label": LABEL_PREFIX + info["name"] + (APPROXIMATE_SUFFIX if approximate else ""),
        "Kind": info["type"],
        "ChannelModel": info["channel_model"],
        "Group": GROUP,
    }
    if approximate:
        item["Approximate"] = True
    return item


def updated(stocks: dict) -> dict:
    result = dict(stocks)
    for key, community in (("Films", COMMUNITY_FILMS), ("Papers", COMMUNITY_PAPERS)):
        kept = [item for item in stocks[key] if not is_community(item["Id"])]
        if any(item.get("Group") == GROUP for item in kept):
            raise ValueError(f"{key}: an entry of the community group is not a community stock")
        result[key] = kept + [entry(stock) for stock in community]
    return result


def render(stocks: dict) -> str:
    # The file is kept with CRLF line ends, two-space indent and a final line end.
    return json.dumps(stocks, indent=2, ensure_ascii=False).replace("\n", "\r\n") + "\r\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stocks", type=Path, default=ROOT / "stocks.json")
    parser.add_argument("--check", action="store_true", help="only report whether the file is up to date")
    args = parser.parse_args()
    current = args.stocks.read_bytes().decode("utf-8")
    text = render(updated(json.loads(current)))
    if args.check:
        print("up to date" if text == current else "stocks.json needs an update")
        return 0 if text == current else 1
    args.stocks.write_bytes(text.encode("utf-8"))
    print(f"Wrote {args.stocks}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
