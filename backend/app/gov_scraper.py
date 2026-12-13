"""Fetch and atomically persist USC listing and PBS weekly SPI reference rates.

USC retail operations have ceased. USC listings are therefore retained as
reference data only and are never described as currently purchasable prices.
PBS SPI prices are survey observations, not retailer offers.
"""

from __future__ import annotations

import argparse
import copy
import io
import json
import logging
import os
import re
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable

import httpx

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DEFAULT_SNAPSHOT_PATH = DATA_DIR / "gov_rates_islamabad.json"
USC_URL = "https://usc.org.pk/uscproducts"
PBS_INDEX_URL = "https://www.pbs.gov.pk/price-statistics/"
PBS_BLOG_URL = "https://www.pbs.gov.pk/blog/"
TIMEOUT_SECONDS = 15.0
LOGGER = logging.getLogger(__name__)

# Aliases are deliberately conservative. Unmapped survey rows stay out of the
# basket instead of being assigned to a similar but different product.
SKU_ALIASES: dict[str, tuple[str, ...]] = {
    "atta_wheat": ("wheat flour", "atta", "flour bag"),
    "cooking_oil": ("cooking oil", "vegetable oil", "oil bottle"),
    "ghee": ("ghee", "banaspati"),
    "eggs": ("eggs", "egg"),
    "chicken": ("chicken", "broiler"),
    "daal_channa": ("chana dal", "channa dal", "pulse gram", "gram pulse"),
    "daal_masoor": ("masoor", "lentil red"),
    "daal_mash": ("mash", "maash"),
    "moong_daal": ("moong", "mung"),
    "white_chana": ("white chana", "chickpeas", "chick pea"),
    "basmati_rice": ("basmati rice", "rice basmati"),
    "potatoes": ("potato", "potatoes"),
    "onions": ("onion", "onions"),
    "tomatoes": ("tomato", "tomatoes"),
    "peas": ("green peas", "peas"),
    "spinach": ("spinach",),
    "yogurt": ("curd", "yogurt", "dahi"),
    "gram_flour": ("gram flour", "besan"),
    "milk_pack": ("milk",),
    "tea_leaves": ("tea", "tea leaves"),
    "sugar": ("sugar",),
    "salt": ("salt",),
    "red_chili": ("chilli powder", "chili powder", "red pepper"),
    "turmeric": ("turmeric", "haldi"),
    "cumin": ("cumin", "zeera"),
    "coriander_powder": ("coriander powder",),
    "garam_masala": ("garam masala",),
    "ginger_garlic": ("ginger garlic", "garlic"),
    "green_chili": ("green chilli", "green chili"),
    "lemon": ("lemon",),
    "coriander_leaves": ("coriander leaves", "fresh coriander"),
    "whole_spices": ("whole spices", "mixed spices"),
    "bread": ("bread",),
}

DEFAULT_PACK_SIZE: dict[str, int] = {
    "atta_wheat": 1000, "cooking_oil": 1000, "ghee": 1000, "eggs": 12,
    "chicken": 1000, "daal_channa": 1000, "daal_masoor": 1000,
    "daal_mash": 1000, "moong_daal": 1000, "white_chana": 1000,
    "basmati_rice": 1000, "potatoes": 1000, "onions": 1000,
    "tomatoes": 1000, "peas": 1000, "spinach": 1000, "yogurt": 1000,
    "gram_flour": 1000, "milk_pack": 1000, "tea_leaves": 190,
    "sugar": 1000, "salt": 800, "red_chili": 200, "turmeric": 100,
    "cumin": 100, "coriander_powder": 100, "garam_masala": 50,
    "ginger_garlic": 200, "green_chili": 200, "lemon": 6,
    "coriander_leaves": 100, "whole_spices": 50, "bread": 1,
}


def normalize_pack_size(quantity: int | float | str, unit: str, target_unit: str) -> int:
    """Convert common retail units to the SKU catalog's g, ml, or pcs unit."""
    try:
        amount = Decimal(str(quantity).replace(",", "").strip())
    except (InvalidOperation, AttributeError) as exc:
        raise ValueError(f"Invalid pack quantity: {quantity!r}") from exc
    source = re.sub(r"[^a-z]", "", unit.casefold())
    target = target_unit.casefold()
    if amount <= 0:
        raise ValueError("Pack quantity must be positive")

    if target == "g" and source in {"kg", "kilo", "kilos", "kilogram", "kilograms"}:
        amount *= 1000
    elif target == "g" and source in {"g", "gm", "gram", "grams"}:
        pass
    elif target == "ml" and source in {"l", "lt", "ltr", "liter", "litre", "liters", "litres"}:
        amount *= 1000
    elif target == "ml" and source in {"ml", "milliliter", "millilitre", "milliliters", "millilitres"}:
        pass
    elif target == "pcs" and source in {"dozen", "doz"}:
        amount *= 12
    elif target == "pcs" and source in {"pc", "pcs", "piece", "pieces", "count", "unit", "units"}:
        pass
    else:
        raise ValueError(f"Cannot convert {unit!r} to {target_unit!r}")
    if amount != amount.to_integral_value():
        raise ValueError("Normalized pack size must be a whole catalog unit")
    return int(amount)


def passes_sanity_bounds(candidate_price: int | float, previous_price: int | float | None) -> bool:
    """Reject nonpositive values and changes beyond a 3x weekly bound."""
    try:
        candidate = float(candidate_price)
        previous = None if previous_price is None else float(previous_price)
    except (TypeError, ValueError):
        return False
    if candidate <= 0:
        return False
    if previous is None:
        return True
    return previous > 0 and previous / 3 <= candidate <= previous * 3


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().casefold()


def _match_sku(text: str) -> str | None:
    normalized = _clean(text)
    for sku_id, aliases in SKU_ALIASES.items():
        if sku_id == "milk_pack" and any(term in normalized for term in ("powder", "condensed", "evaporated", "dried")):
            continue
        if sku_id == "tea_leaves" and ("prepared" in normalized or "per cup" in normalized):
            continue
        if any(re.search(rf"(?<![a-z]){re.escape(alias)}(?![a-z])", normalized) for alias in aliases):
            return sku_id
    return None


def _pack_from_text(text: str, sku_id: str, unit: str) -> int:
    match = re.search(
        r"(?<!\d)(\d+(?:[.,]\d+)?)\s*(kilograms?|kilos?|kg|grams?|gm|g|litres?|liters?|ltr|lt|ml|dozen|doz|pieces?|pcs?|units?)\b",
        text,
        flags=re.IGNORECASE,
    )
    if not match:
        return DEFAULT_PACK_SIZE[sku_id]
    return normalize_pack_size(match.group(1), match.group(2), unit)


class _TableRows(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[list[str]] = []
        self._row: list[str] | None = None
        self._cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "tr":
            self._row = []
        elif tag.lower() in {"td", "th"} and self._row is not None:
            self._cell = []

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in {"td", "th"} and self._row is not None and self._cell is not None:
            self._row.append(" ".join(self._cell).strip())
            self._cell = None
        elif tag.lower() == "tr" and self._row is not None:
            if self._row:
                self.rows.append(self._row)
            self._row = None
            self._cell = None


def _price_from_cells(cells: list[str]) -> int | None:
    for cell in reversed(cells):
        match = re.search(r"(?<!\w)(\d[\d,]*(?:\.\d{1,2})?)(?!\w)", cell)
        if match:
            try:
                value = Decimal(match.group(1).replace(",", ""))
            except InvalidOperation:
                continue
            if value > 0:
                return int(value.quantize(Decimal("1")))
    return None


def parse_usc_html(html: str, *, fetched_at: str | None = None) -> list[dict[str, Any]]:
    """Extract recognized product rows from USC's public product-price table."""
    parser = _TableRows()
    parser.feed(html)
    rates = []
    for cells in parser.rows:
        text = " ".join(cells)
        sku_id = _match_sku(text)
        price = _price_from_cells(cells)
        if sku_id is None or price is None:
            continue
        # Catalog units are fixed by this app. The text must not override them.
        unit = "ml" if sku_id in {"cooking_oil", "ghee", "milk_pack"} else (
            "pcs" if sku_id in {"eggs", "lemon", "bread"} else "g"
        )
        try:
            size = _pack_from_text(text, sku_id, unit)
        except ValueError:
            continue
        rates.append({
            "sku_id": sku_id,
            "pack_size": size,
            "unit": unit,
            "price_pkr": price,
            "label": f"USC listing {size} {unit}",
            "source": "usc_listing_reference",
            "source_url": USC_URL,
            "fetched_at": fetched_at or _now_iso(),
        })
    if not rates:
        raise ValueError("USC page did not contain any recognized product-price rows")
    return _deduplicate_rates(rates)


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            self._href = next((value for key, value in attrs if key.lower() == "href"), None)
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._href is not None:
            self.links.append((" ".join(self._text).strip(), self._href))
            self._href = None
            self._text = []


def _extract_links(html: str, base_url: str) -> list[tuple[str, str]]:
    from urllib.parse import urljoin

    parser = _Links()
    parser.feed(html)
    return [(label, urljoin(base_url, href)) for label, href in parser.links if href]


def _latest_pbs_xlsx(get: Callable[..., Any]) -> tuple[bytes, str, str]:
    page = get(PBS_BLOG_URL, timeout=TIMEOUT_SECONDS)
    page.raise_for_status()
    links = _extract_links(page.text, PBS_BLOG_URL)
    latest_link = next((
        href for label, href in links
        if "weekly sensitive price indicator" in _clean(label)
    ), None)
    spreadsheet = next((
        href for label, href in links
        if "annex" in _clean(label) and href.lower().split("?")[0].endswith((".xlsx", ".xlsm"))
    ), None)
    article_html = ""
    article_url = latest_link
    if article_url:
        article = get(article_url, timeout=TIMEOUT_SECONDS)
        article.raise_for_status()
        article_html = article.text
        if not spreadsheet:
            links = _extract_links(article_html, article_url)
            spreadsheet = next((
                href for label, href in links
                if "annex" in _clean(label) and href.lower().split("?")[0].endswith((".xlsx", ".xlsm"))
            ), None)
    if not spreadsheet:
        raise ValueError("PBS page did not expose a weekly SPI annexure spreadsheet")
    response = get(spreadsheet, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    date_match = re.search(r"(\d{1,2})[._-](\d{1,2})[._-](\d{4})", spreadsheet)
    if not date_match:
        date_match = re.search(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", article_html)
    week_ended = None
    if date_match:
        try:
            week_ended = date(int(date_match.group(3)), int(date_match.group(2)), int(date_match.group(1))).isoformat()
        except ValueError:
            week_ended = None
    return response.content, spreadsheet, week_ended or date.today().isoformat()


def _as_number(value: Any) -> float | None:
    if isinstance(value, (int, float, Decimal)) and not isinstance(value, bool):
        return float(value)
    if isinstance(value, str):
        match = re.search(r"\d[\d,]*(?:\.\d+)?", value)
        if match:
            try:
                return float(match.group(0).replace(",", ""))
            except ValueError:
                return None
    return None


def _islamabad_average_column(header_rows: list[tuple[Any, ...]], width: int) -> int | None:
    cells = [[_clean(str(value)) if value is not None else "" for value in row] for row in header_rows]
    islamabad_cols = [
        column for row in cells for column, value in enumerate(row[:width]) if "islamabad" in value
    ]
    if not islamabad_cols:
        return None
    start = min(islamabad_cols)
    end = min(width, start + 5)
    for column in range(start, end):
        if any("average" in row[column] or re.search(r"\bavg\b", row[column]) for row in cells if column < len(row)):
            return column
    return min(start + 1, width - 1)


def parse_pbs_xlsx(
    payload: bytes,
    *,
    source_url: str,
    week_ended_on: str,
    fetched_at: str | None = None,
) -> list[dict[str, Any]]:
    """Read Islamabad weekly SPI observations from a PBS annexure workbook."""
    try:
        from openpyxl import load_workbook
    except ImportError as exc:  # pragma: no cover - dependency is declared
        raise RuntimeError("PBS Excel parsing requires openpyxl") from exc
    try:
        workbook = load_workbook(io.BytesIO(payload), data_only=True, read_only=True)
    except Exception as exc:
        raise ValueError("PBS annexure is not a readable Excel workbook") from exc
    rates: list[dict[str, Any]] = []
    for sheet in workbook.worksheets:
        rows = list(sheet.iter_rows(values_only=True))
        if not rows:
            continue
        header_limit = min(10, len(rows))
        width = max((len(row) for row in rows[:header_limit]), default=0)
        islamabad_col = _islamabad_average_column(rows[:header_limit], width)
        for row in rows:
            cells = ["" if value is None else str(value) for value in row]
            item_text = " ".join(cells[: min(5, len(cells))])
            sku_id = _match_sku(item_text)
            if sku_id is None:
                continue
            values = list(row)
            price = _as_number(values[islamabad_col]) if islamabad_col is not None and islamabad_col < len(values) else None
            if price is None:
                numeric = [_as_number(value) for value in values[2:]]
                numeric = [value for value in numeric if value is not None and value > 0]
                if not numeric:
                    continue
                price = numeric[min(1, len(numeric) - 1)]
            unit = "ml" if sku_id in {"cooking_oil", "ghee", "milk_pack"} else (
                "pcs" if sku_id in {"eggs", "lemon", "bread"} else "g"
            )
            try:
                size = _pack_from_text(item_text, sku_id, unit)
            except ValueError:
                continue
            rates.append({
                "sku_id": sku_id,
                "pack_size": size,
                "unit": unit,
                "price_pkr": int(Decimal(str(price)).quantize(Decimal("1"))),
                "label": f"PBS SPI {size} {unit}",
                "source": "pbs_spi_survey",
                "source_item": item_text,
                "source_url": source_url,
                "week_ended_on": week_ended_on,
                "fetched_at": fetched_at or _now_iso(),
                "reference_only": True,
            })
    workbook.close()
    if not rates:
        raise ValueError("PBS workbook did not contain recognized Islamabad commodity prices")
    return _deduplicate_rates(rates)


def fetch_usc_rates(get: Callable[..., Any] = httpx.get) -> list[dict[str, Any]]:
    response = get(USC_URL, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    return parse_usc_html(response.text)


def fetch_pbs_rates(get: Callable[..., Any] = httpx.get) -> tuple[list[dict[str, Any]], str]:
    payload, source_url, week_ended = _latest_pbs_xlsx(get)
    return parse_pbs_xlsx(payload, source_url=source_url, week_ended_on=week_ended), week_ended


def _deduplicate_rates(rates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    unique: dict[tuple[str, int, str], dict[str, Any]] = {}
    for rate in rates:
        key = (rate["sku_id"], rate["pack_size"], rate["unit"])
        unique[key] = rate
    return list(unique.values())


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _base_snapshot() -> dict[str, Any]:
    return {
        "schema_version": 1,
        "last_synced_at": None,
        "sources": {
            "usc": {"status": "inactive", "operational": False, "rates": [], "last_success_at": None,
                    "notice": "USC retail operations have ceased; any listing is reference-only."},
            "pbs": {"status": "not_synced", "operational": False, "rates": [], "week_ended_on": None,
                    "last_success_at": None, "notice": "PBS SPI figures are survey references, not retail offers."},
        },
    }


def _previous_prices(source_record: dict[str, Any]) -> dict[tuple[str, int, str], float]:
    return {
        (row["sku_id"], row["pack_size"], row["unit"]): float(row["price_pkr"])
        for row in source_record.get("rates", [])
        if isinstance(row.get("price_pkr"), (int, float))
    }


def _filter_sane_rates(rates: list[dict[str, Any]], previous: dict[str, Any]) -> list[dict[str, Any]]:
    known = _previous_prices(previous)
    accepted = []
    for rate in rates:
        key = (rate["sku_id"], rate["pack_size"], rate["unit"])
        if passes_sanity_bounds(rate.get("price_pkr"), known.get(key)):
            accepted.append(rate)
        else:
            LOGGER.warning("Rejected out-of-bounds government rate for %s (%s)", rate.get("sku_id"), key)
    return accepted


def _atomic_write(path: Path, snapshot: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def sync_rates(
    *,
    snapshot_path: Path = DEFAULT_SNAPSHOT_PATH,
    get: Callable[..., Any] = httpx.get,
) -> dict[str, Any]:
    """Fetch sources independently; retain last-good data on every source error."""
    path = Path(snapshot_path)
    original_bytes = path.read_bytes() if path.exists() else None
    if original_bytes is None:
        snapshot = _base_snapshot()
    else:
        try:
            snapshot = json.loads(original_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"Existing snapshot is invalid JSON: {path}") from exc
    snapshot = copy.deepcopy(snapshot)
    snapshot.setdefault("sources", {}).setdefault("usc", _base_snapshot()["sources"]["usc"])
    snapshot.setdefault("sources", {}).setdefault("pbs", _base_snapshot()["sources"]["pbs"])
    successes: list[str] = []

    try:
        rates = fetch_usc_rates(get)
        rates = _filter_sane_rates(rates, snapshot["sources"]["usc"])
        if not rates:
            raise ValueError("USC returned no rates within the sanity bounds")
        snapshot["sources"]["usc"].update({
            "status": "inactive_reference", "operational": False, "rates": rates,
            "last_success_at": _now_iso(),
            "notice": "USC retail operations have ceased; scraped listings are unverified reference data only.",
        })
        successes.append("usc")
    except Exception as exc:
        LOGGER.warning("USC rate sync failed; retaining last-good snapshot: %s", exc)

    try:
        rates, week_ended = fetch_pbs_rates(get)
        rates = _filter_sane_rates(rates, snapshot["sources"]["pbs"])
        if not rates:
            raise ValueError("PBS returned no rates within the sanity bounds")
        snapshot["sources"]["pbs"].update({
            "status": "reference_only", "operational": False, "rates": rates,
            "week_ended_on": week_ended, "last_success_at": _now_iso(),
            "notice": "PBS SPI prices are weekly survey observations, not retailer offers.",
        })
        successes.append("pbs")
    except Exception as exc:
        LOGGER.warning("PBS rate sync failed; retaining last-good snapshot: %s", exc)

    if successes:
        snapshot["last_synced_at"] = _now_iso()
        _atomic_write(path, snapshot)
    elif original_bytes is None:
        # Keep the first-run failure atomic too: do not create a misleading empty file.
        return {"updated_sources": [], "snapshot_path": str(path), "preserved_last_good": True}
    else:
        return {"updated_sources": [], "snapshot_path": str(path), "preserved_last_good": True}
    return {"updated_sources": successes, "snapshot_path": str(path), "preserved_last_good": False}


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync weekly USC and PBS reference rates")
    parser.add_argument("--sync", action="store_true", help="fetch sources and atomically update the snapshot")
    args = parser.parse_args()
    if args.sync:
        result = sync_rates()
        print(json.dumps(result, ensure_ascii=False))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
