"""Fetch all US/English Pokemon sets and cards from TCGCSV bulk endpoints."""

import argparse
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Project paths
ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
OUTPUT_FILE = DATA_DIR / "us_card_catalog.csv"
HISTORY_FILE = DATA_DIR / "price_history.csv"
SYNC_STAMP_FILE = DATA_DIR / ".last_tcgcsv_sync"

# TCGCSV configuration (English Pokemon categoryId = 3)
TCGCSV_BASE = "https://tcgcsv.com"
POKEMON_CATEGORY_ID = 3
MAX_WORKERS = 16

REQUEST_HEADERS = {"User-Agent": "PokemonCollectionPlanner/1.0"}
_thread_local = threading.local()

CATALOG_COLUMNS = [
    "card_id",
    "card_name",
    "local_id",
    "set_id",
    "set_name",
    "rarity",
    "variant",
    "image_url",
    "product_url",
    "tcg_market_usd",
    "tcg_low_usd",
    "tcg_mid_usd",
    "tcg_direct_low_usd",
    "low_vs_market_pct",
    "market_status",
    "demand_level",
    "trend_label",
    "trend_pct",
    "trend_source",
    "fetched_at",
]


def _get_session() -> requests.Session:
    """Return a thread-local HTTP session configured with retries and User-Agent."""
    session = getattr(_thread_local, "session", None)
    if session is None:
        session = requests.Session()
        session.headers.update(REQUEST_HEADERS)
        retry = Retry(
            total=3,
            backoff_factor=0.3,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET",),
        )
        adapter = HTTPAdapter(max_retries=retry, pool_connections=32, pool_maxsize=32)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        _thread_local.session = session
    return session


def _positive_float(value: Any, decimals: int = 2) -> float | None:
    """Convert numeric values > 0 to rounded float; return None otherwise."""
    if isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0:
        return round(float(value), decimals)
    return None


def fetch_last_updated() -> str:
    """Fetch TCGCSV's daily sync timestamp."""
    resp = _get_session().get(f"{TCGCSV_BASE}/last-updated.txt", timeout=15)
    resp.raise_for_status()
    return resp.text.strip()


def clean_set_name(raw_name: str) -> str:
    """Remove leading series/ID prefixes like 'SV08: ', 'ME06: ', 'SM - ' from set names."""
    cleaned = re.sub(
        r"^(?:MEE?|SVE?|SWSH|SM|XY)\d*(?:\.\d+)?(?::\s*|\s+-\s+)",
        "",
        raw_name.strip(),
    )
    return cleaned.strip()


def select_all_english_groups(groups: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep all US/English Pokemon sets (excluding JP-exclusive kits)."""
    english_groups = [
        g
        for g in groups
        if "(jp exclusive)" not in str(g.get("name", "")).lower()
    ]
    return sorted(english_groups, key=lambda g: str(g.get("publishedOn", "")), reverse=True)


def fetch_group_bundle(group: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    """Fetch products and prices JSON for one TCGCSV groupId (2 requests total)."""
    gid = int(group["groupId"])
    session = _get_session()
    prod_resp = session.get(f"{TCGCSV_BASE}/tcgplayer/{POKEMON_CATEGORY_ID}/{gid}/products", timeout=25)
    prod_resp.raise_for_status()
    price_resp = session.get(f"{TCGCSV_BASE}/tcgplayer/{POKEMON_CATEGORY_ID}/{gid}/prices", timeout=25)
    price_resp.raise_for_status()
    return group, prod_resp.json().get("results", []), price_resp.json().get("results", [])


def extract_card_metadata(product: dict[str, Any]) -> tuple[bool, str, str]:
    """Verify product is an individual card (has Number or Rarity) and extract metadata."""
    ext = product.get("extendedData") or []
    attrs: dict[str, str] = {}
    for item in ext:
        if isinstance(item, dict) and item.get("name"):
            attrs[str(item["name"])] = str(item.get("value", "")).strip()

    has_number = "Number" in attrs and bool(attrs["Number"])
    has_rarity = "Rarity" in attrs and bool(attrs["Rarity"])
    if not (has_number or has_rarity):
        return False, "", ""

    return True, attrs.get("Number", ""), attrs.get("Rarity", "Standard")


def clean_card_name(raw_name: str, local_id: str) -> str:
    """Strip duplicated ' - <number>' suffix from TCGplayer product names."""
    name = raw_name.strip()
    if local_id:
        suffix = f" - {local_id}"
        if name.endswith(suffix):
            return name[: -len(suffix)].strip()
    return name


def update_price_history(today_iso: str, current_rows: list[dict[str, Any]]) -> dict[str, tuple[str, float]]:
    """Append today's priced cards to data/price_history.csv and return earliest price within 30d."""
    cutoff_iso = (datetime.fromisoformat(today_iso) - timedelta(days=30)).date().isoformat()

    priced_records = [
        {
            "snapshot_date": today_iso,
            "card_id": r["card_id"],
            "market_price_usd": r["tcg_market_usd"],
        }
        for r in current_rows
        if r["tcg_market_usd"] is not None
    ]
    today_df = pd.DataFrame(priced_records)

    if HISTORY_FILE.exists():
        hist_df = pd.read_csv(HISTORY_FILE, dtype={"snapshot_date": str, "card_id": str})
        combined = pd.concat([hist_df, today_df], ignore_index=True)
    else:
        combined = today_df

    if combined.empty:
        return {}

    combined = combined.drop_duplicates(subset=["snapshot_date", "card_id"], keep="last")
    combined = combined.sort_values(["card_id", "snapshot_date"]).reset_index(drop=True)
    combined.to_csv(HISTORY_FILE, index=False)

    window_df = combined[combined["snapshot_date"] >= cutoff_iso]
    earliest_map: dict[str, tuple[str, float]] = {}
    for cid, grp in window_df.groupby("card_id"):
        if len(grp) >= 2:
            first_row = grp.iloc[0]
            earliest_map[str(cid)] = (str(first_row["snapshot_date"]), float(first_row["market_price_usd"]))

    return earliest_map


def classify_trend(
    card_id: str,
    market_usd: float | None,
    low_usd: float | None,
    today_iso: str,
    earliest_map: dict[str, tuple[str, float]],
) -> tuple[str, float | None, str]:
    """Use multi-day price history when available, or live listing pressure on Day 1."""
    if market_usd is None or market_usd <= 0:
        return "Stable", None, "listing_pressure"

    if card_id in earliest_map:
        first_date, first_price = earliest_map[card_id]
        if first_date != today_iso and first_price > 0:
            pct = round(((market_usd - first_price) / first_price) * 100.0, 1)
            if pct > 5.0:
                return "Rising", pct, "history"
            if pct < -5.0:
                return "Cooling", pct, "history"
            return "Stable", pct, "history"

    if low_usd is None or low_usd <= 0:
        return "Stable", None, "listing_pressure"

    pct = round(((low_usd - market_usd) / market_usd) * 100.0, 1)
    if low_usd >= market_usd * 0.92:
        return "High Buy Pressure", pct, "listing_pressure"
    if low_usd <= market_usd * 0.78:
        return "Undercutting", pct, "listing_pressure"
    return "Stable", pct, "listing_pressure"


def classify_market_gap(market_usd: float | None, low_usd: float | None) -> tuple[float | None, str]:
    """Compare cheapest Buy Now listing (lowPrice) against lagging Market Price."""
    if market_usd is None or market_usd <= 0 or low_usd is None or low_usd <= 0:
        return None, "Fairly Priced"

    gap_pct = round(((low_usd - market_usd) / market_usd) * 100.0, 1)
    if low_usd >= market_usd * 1.15:
        return gap_pct, "Supply Squeeze"
    if low_usd <= market_usd * 0.88:
        return gap_pct, "Under-Market Lead"
    return gap_pct, "Fairly Priced"


def run_sync(args: argparse.Namespace) -> None:
    start_time = time.time()
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    remote_stamp = fetch_last_updated()
    if not args.force and SYNC_STAMP_FILE.exists() and OUTPUT_FILE.exists():
        local_stamp = SYNC_STAMP_FILE.read_text(encoding="utf-8").strip()
        if local_stamp == remote_stamp:
            print(
                f"Local catalog is already up to date (TCGCSV last-updated: {remote_stamp}). "
                "Use --force to rebuild."
            )
            return

    print(f"TCGCSV remote last-updated: {remote_stamp}")
    groups_resp = _get_session().get(
        f"{TCGCSV_BASE}/tcgplayer/{POKEMON_CATEGORY_ID}/groups", timeout=20
    )
    groups_resp.raise_for_status()
    all_groups = groups_resp.json().get("results", [])

    now_cst = datetime.now(ZoneInfo("America/Chicago"))
    today_iso = now_cst.date().isoformat()
    fetched_at = now_cst.strftime("%b %d, %Y %I:%M %p %Z")

    target_groups = select_all_english_groups(all_groups)
    print(f"Fetching all cards across {len(target_groups)} English Pokemon sets...")

    raw_rows: list[dict[str, Any]] = []
    warnings = 0
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(fetch_group_bundle, g): g for g in target_groups}
        for future in as_completed(futures):
            grp = futures[future]
            try:
                group, products, prices = future.result()
            except Exception as exc:
                warnings += 1
                print(f"  Warning: failed set '{grp['name']}' ({exc})")
                continue

            # Pick the priced printing with highest marketPrice (or midPrice/lowPrice fallback)
            best_price_by_pid: dict[int, dict[str, Any]] = {}
            best_score_by_pid: dict[int, float] = {}
            for pr in prices:
                pid = pr.get("productId")
                if pid is None:
                    continue
                score = (
                    _positive_float(pr.get("marketPrice"))
                    or _positive_float(pr.get("midPrice"))
                    or _positive_float(pr.get("lowPrice"))
                )
                if score is None:
                    continue
                pid_int = int(pid)
                if pid_int not in best_score_by_pid or score > best_score_by_pid[pid_int]:
                    best_score_by_pid[pid_int] = score
                    best_price_by_pid[pid_int] = pr

            set_name = clean_set_name(str(group.get("name", "")))
            set_id = str(group["groupId"])

            for prod in products:
                is_card, local_id, rarity = extract_card_metadata(prod)
                if not is_card:
                    continue
                pid = int(prod["productId"])
                pr = best_price_by_pid.get(pid) or {}

                mkt = _positive_float(pr.get("marketPrice"))
                mid = _positive_float(pr.get("midPrice"))
                low = _positive_float(pr.get("lowPrice"))
                direct = _positive_float(pr.get("directLowPrice"))
                primary_mkt = mkt or mid or low

                if primary_mkt is None:
                    demand_level = "Unpriced"
                elif direct is not None and low is not None and primary_mkt >= 15.00:
                    demand_level = "High Demand"
                else:
                    demand_level = "Steady Demand"

                gap_pct, market_status = classify_market_gap(primary_mkt, low)

                raw_rows.append(
                    {
                        "card_id": str(pid),
                        "card_name": clean_card_name(str(prod.get("name", "Unknown")), local_id),
                        "local_id": local_id,
                        "set_id": set_id,
                        "set_name": set_name,
                        "rarity": rarity or "Standard",
                        "variant": str(pr.get("subTypeName", "")),
                        "image_url": str(prod.get("imageUrl", "")),
                        "product_url": str(prod.get("url", "")),
                        "tcg_market_usd": primary_mkt,
                        "tcg_low_usd": low,
                        "tcg_mid_usd": mid,
                        "tcg_direct_low_usd": direct,
                        "low_vs_market_pct": gap_pct,
                        "market_status": market_status,
                        "demand_level": demand_level,
                        "fetched_at": fetched_at,
                    }
                )

    if warnings:
        print(f"Completed with {warnings} set fetch warnings.")

    if not raw_rows:
        print("No English single cards retrieved.")
        return

    earliest_map = update_price_history(today_iso, raw_rows)
    for r in raw_rows:
        lbl, pct, src = classify_trend(
            r["card_id"], r["tcg_market_usd"], r["tcg_low_usd"], today_iso, earliest_map
        )
        r["trend_label"] = lbl
        r["trend_pct"] = pct
        r["trend_source"] = src

    df = pd.DataFrame(raw_rows)[CATALOG_COLUMNS]
    df["_sort_usd"] = df["tcg_market_usd"].fillna(-1.0)
    df = df.sort_values(["_sort_usd", "card_id"], ascending=[False, True]).drop(columns=["_sort_usd"]).reset_index(drop=True)
    df.to_csv(OUTPUT_FILE, index=False)
    SYNC_STAMP_FILE.write_text(remote_stamp, encoding="utf-8")

    elapsed = time.time() - start_time
    priced_total = int(df["tcg_market_usd"].notna().sum())
    high_demand = int((df["demand_level"] == "High Demand").sum())
    squeeze_hd = int(((df["demand_level"] == "High Demand") & (df["market_status"] == "Supply Squeeze")).sum())
    under_hd = int(((df["demand_level"] == "High Demand") & (df["market_status"] == "Under-Market Lead")).sum())
    squeeze_all = int((df["market_status"] == "Supply Squeeze").sum())
    under_all = int((df["market_status"] == "Under-Market Lead").sum())

    print("\n--- US Pokemon Card Catalog Summary (TCGCSV) ---")
    print(f"Sets with cards loaded: {df['set_id'].nunique()} / {len(target_groups)}")
    print(f"Total US single cards saved: {len(df):,} (with US price: {priced_total:,})")
    print(f"High Demand cards: {high_demand:,}")
    print(f"Supply Squeeze cards: {squeeze_all:,} all ({squeeze_hd:,} High Demand)")
    print(f"Under-Market Lead cards: {under_all:,} all ({under_hd:,} High Demand)")
    print(f"Completed in {elapsed:.2f}s -> {OUTPUT_FILE}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch all US/English Pokemon sets and cards from TCGCSV."
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Rebuild catalog even if TCGCSV last-updated.txt matches local sync stamp.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_sync(args)


if __name__ == "__main__":
    main()
