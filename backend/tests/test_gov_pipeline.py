from __future__ import annotations

import json
from io import BytesIO
from pathlib import Path

import pytest
from openpyxl import Workbook

from app.data_loader import GOVERNMENT_STORE_ID, load_catalogs
from app.gov_scraper import (
    PBS_BLOG_URL,
    USC_URL,
    normalize_pack_size,
    parse_pbs_xlsx,
    parse_usc_html,
    passes_sanity_bounds,
    sync_rates,
)
from app.local_mix import compute_best_value_mix
from app.main import create_app
from app.pricing_engine import quote_all_stores
from app.fallback_service import select_fallback_schedule
from fastapi.testclient import TestClient


class FakeResponse:
    def __init__(self, *, text: str = "", content: bytes = b""):
        self.text = text
        self.content = content or text.encode("utf-8")

    def raise_for_status(self) -> None:
        return None


def _xlsx_bytes() -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["Commodity", "Unit", "Islamabad Minimum", "Islamabad Average", "Islamabad Maximum"])
    sheet.append(["Potato", "1 Kg", 60, 78, 110])
    sheet.append(["Tea Prepared Ordinary Per Cup", "Per Cup", 50, 56, 60])
    sheet.append(["Milk Powder", "1 Kg", 900, 950, 1000])
    stream = BytesIO()
    workbook.save(stream)
    workbook.close()
    return stream.getvalue()


def test_unit_normalization_and_sanity_bounds():
    assert normalize_pack_size("1.5", "kg", "g") == 1500
    assert normalize_pack_size(2, "litres", "ml") == 2000
    assert normalize_pack_size(2, "dozen", "pcs") == 24
    with pytest.raises(ValueError):
        normalize_pack_size(1, "kg", "ml")
    with pytest.raises(ValueError):
        normalize_pack_size(0, "g", "g")

    assert not passes_sanity_bounds(0, 100)
    assert not passes_sanity_bounds(-3, None)
    assert passes_sanity_bounds(100, None)
    assert passes_sanity_bounds(300, 100)
    assert passes_sanity_bounds(100 / 3, 100)
    assert not passes_sanity_bounds(301, 100)
    assert not passes_sanity_bounds(33, 100)


def test_usc_and_pbs_parsers_normalize_realistic_rows():
    rates = parse_usc_html(
        "<table><tr><th>Product</th><th>Price</th></tr>"
        "<tr><td>Cooking Oil Bottle 1 L</td><td>Rs. 1,240.00</td></tr></table>"
    )
    assert len(rates) == 1
    assert rates[0]["sku_id"] == "cooking_oil"
    assert rates[0]["pack_size"] == 1000
    assert rates[0]["unit"] == "ml"
    assert rates[0]["price_pkr"] == 1240
    assert rates[0]["source_url"] == USC_URL
    pbs = parse_pbs_xlsx(
        _xlsx_bytes(), source_url="https://pbs.gov.pk/spi.xlsx", week_ended_on="2026-12-10",
    )
    assert pbs[0]["sku_id"] == "potatoes"
    assert pbs[0]["pack_size"] == 1000
    assert pbs[0]["price_pkr"] == 78
    assert pbs[0]["source"] == "pbs_spi_survey"
    assert {row["sku_id"] for row in pbs} == {"potatoes"}


@pytest.mark.parametrize("failure_kind", ["http_error", "malformed_html"])
def test_failed_or_malformed_government_sources_preserve_snapshot_atomically(
    tmp_path: Path, failure_kind: str,
):
    snapshot_path = tmp_path / "gov_rates_islamabad.json"
    original = b'{ "last_synced_at": "last-good", "sources": {"usc": {"rates": []}, "pbs": {"rates": []}} }\n'
    snapshot_path.write_bytes(original)

    def failed_get(url: str, **_: object) -> FakeResponse:
        if failure_kind == "http_error":
            raise OSError(f"network unavailable: {url}")
        if url == USC_URL:
            return FakeResponse(text="<html><body>temporarily unavailable</body></html>")
        if url == PBS_BLOG_URL:
            return FakeResponse(text="<html><body><h1>maintenance</h1></body></html>")
        return FakeResponse(text="<html><body>no weekly annexure</body></html>")

    result = sync_rates(snapshot_path=snapshot_path, get=failed_get)
    assert result["updated_sources"] == []
    assert result["preserved_last_good"] is True
    assert snapshot_path.read_bytes() == original
    assert not snapshot_path.with_name(snapshot_path.name + ".tmp").exists()


def test_partial_sync_keeps_failed_source_last_good(tmp_path: Path):
    snapshot_path = tmp_path / "gov_rates_islamabad.json"
    existing = {
        "schema_version": 1,
        "last_synced_at": "old-time",
        "sources": {
            "usc": {"status": "inactive", "rates": [{
                "sku_id": "daal_channa", "pack_size": 500, "unit": "g", "price_pkr": 100,
                "label": "old", "source": "usc_listing_reference",
            }]},
            "pbs": {"status": "reference_only", "rates": [], "week_ended_on": None},
        },
    }
    snapshot_path.write_text(json.dumps(existing), encoding="utf-8")

    def partial_get(url: str, **_: object) -> FakeResponse:
        if url == USC_URL:
            raise OSError("USC source offline")
        if url == PBS_BLOG_URL:
            return FakeResponse(text=(
                '<a href="https://pbs.gov.pk/weekly-sensitive-price-indicator-spi-for-the-week-ended-on-10-12-2026/">'
                "Weekly Sensitive Price Indicator</a>"
            ))
        if "weekly-sensitive-price-indicator" in url:
            return FakeResponse(text='<a href="https://pbs.gov.pk/files/SPI-Annexture_10.12.2026.xlsx">Annexure [Excel]</a>')
        return FakeResponse(content=_xlsx_bytes())

    result = sync_rates(snapshot_path=snapshot_path, get=partial_get)
    saved = json.loads(snapshot_path.read_text(encoding="utf-8"))
    assert result["updated_sources"] == ["pbs"]
    assert saved["sources"]["usc"] == existing["sources"]["usc"]
    assert saved["sources"]["pbs"]["rates"][0]["sku_id"] == "potatoes"
    assert saved["last_synced_at"] != "old-time"


def test_usc_local_market_is_reference_only_and_excluded_from_store_ranking():
    catalogs = load_catalogs()
    schedule = select_fallback_schedule(
        days=2, meals_per_day=3, headcount=4, budget_pkr=12000,
        recipes=catalogs["recipes"],
    )
    government = catalogs["stores"][GOVERNMENT_STORE_ID]
    assert set(government["products"]) == set(catalogs["skus"])
    assert all(item["packs"] for item in government["products"].values())
    assert government["delivery_available"] is False
    assert government["purchaseable"] is False
    assert set(government["zone_fees"].values()) == {0}

    ranked = quote_all_stores(
        schedule=schedule, budget_pkr=12000, headcount=4, meals_per_day=3,
        zone_id="G_SECTORS", excluded_sku_ids=set(), catalogs=catalogs,
    )
    assert len(ranked) == 5
    assert [row["rank"] for row in ranked] == list(range(1, 6))
    assert ranked == sorted(ranked, key=lambda row: (row["total_cost_pkr"], row["estimated_delivery_mins"]))
    assert GOVERNMENT_STORE_ID not in {row["store_id"] for row in ranked}


def test_weekly_sync_scheduler_is_saturday_2300_pakistan_time(monkeypatch):
    monkeypatch.setenv("ENABLE_WEEKLY_CRON", "true")
    app = create_app()
    with TestClient(app):
        scheduler = app.state.gov_rates_scheduler
        assert scheduler is not None
        job = scheduler.get_job("weekly-government-rate-sync")
        assert job is not None
        assert str(job.trigger.timezone) == "Asia/Karachi"
        assert "day_of_week='sat'" in str(job.trigger)
        assert "hour='23'" in str(job.trigger)
        assert "minute='0'" in str(job.trigger)
