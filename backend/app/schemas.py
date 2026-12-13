"""Pydantic request and response models for the v1 API.

The frozen API_CONTRACT.md mentioned by the handoff is not present in this
checkout. These models follow the field names and constraints in the available
frontend/backend handoffs and source-of-truth docs.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

ZoneId = Literal["F_SECTORS", "G_SECTORS", "I_SECTORS", "E_SECTORS", "BLUE_AREA", "DHA_BAHRIA"]
Slot = Literal["breakfast", "lunch", "dinner"]
DietaryCondition = Literal[
    "high_bp", "low_bp", "diabetic_friendly", "no_eggs", "no_dairy",
    "gluten_free", "low_uric_acid", "vegetarian", "low_spice_gerd",
]
LanguageText = Annotated[str, Field(min_length=1)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class PlanRequest(StrictModel):
    budget_pkr: int = Field(ge=500)
    days: int = Field(ge=1, le=14)
    headcount: int = Field(ge=1, le=15)
    meals_per_day: Literal[2, 3]
    zone_id: ZoneId | None = "G_SECTORS"
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    location_label: str | None = Field(default=None, max_length=160)
    preferences_text: str = Field(default="", max_length=1000)
    dietary_conditions: list[DietaryCondition] = Field(default_factory=list, max_length=9)
    excluded_sku_ids: list[str] = Field(default_factory=list, max_length=33)
    pantry_text: str = Field(default="", max_length=1000)
    already_at_home_text: str = Field(default="", max_length=1000)

    @model_validator(mode="after")
    def validate_location_pair(self) -> "PlanRequest":
        if (self.lat is None) != (self.lng is None):
            raise ValueError("lat and lng must be supplied together")
        if self.lat is None and self.zone_id is None:
            raise ValueError("provide GPS coordinates or a zone_id")
        return self


class ScheduledMealInput(StrictModel):
    slot: Slot
    recipe_id: str = Field(min_length=1, max_length=80)


class ScheduleDayInput(StrictModel):
    day: int = Field(ge=1, le=14)
    meals: list[ScheduledMealInput] = Field(min_length=1, max_length=3)


class RecalculateRequest(StrictModel):
    budget_pkr: int = Field(ge=500)
    headcount: int = Field(ge=1, le=15)
    meals_per_day: Literal[2, 3]
    zone_id: ZoneId = "G_SECTORS"
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    location_label: str | None = Field(default=None, max_length=160)
    excluded_sku_ids: list[str] = Field(default_factory=list, max_length=33)
    dietary_conditions: list[DietaryCondition] = Field(max_length=9)
    schedule: list[ScheduleDayInput] = Field(min_length=1, max_length=14)

    @model_validator(mode="after")
    def validate_location_pair(self) -> "RecalculateRequest":
        if (self.lat is None) != (self.lng is None):
            raise ValueError("lat and lng must be supplied together")
        return self


class DishMeta(StrictModel):
    recipe_id: str
    name_en: str
    name_ur: str
    tier: Literal["economy", "mid", "treat"]


class PantrySkuMeta(StrictModel):
    sku_id: str
    name_en: str
    name_ur: str


class DietaryOption(StrictModel):
    condition_id: DietaryCondition
    name_en: str
    name_ur: str


class ZoneMeta(StrictModel):
    zone_id: ZoneId
    name_en: str
    name_ur: str
    sectors: list[str]


class MetaResponse(StrictModel):
    dish_catalog: list[DishMeta]
    pantry_staples: list[PantrySkuMeta]
    zones: list[ZoneMeta]
    slots_per_day: list[Slot]
    dietary_options: list[DietaryOption]


class ResolvedZone(StrictModel):
    zone_id: ZoneId
    name_en: str
    name_ur: str
    matched_by: Literal["manual", "gps_nearest"]
    lat: float | None = None
    lng: float | None = None
    location_label: str | None = None


class ScheduledMeal(StrictModel):
    slot: Slot
    recipe_id: str
    name_en: str
    name_ur: str


class ScheduleDay(StrictModel):
    day: int = Field(ge=1, le=14)
    meals: list[ScheduledMeal] = Field(min_length=1, max_length=3)


class MealPlan(StrictModel):
    summary_en: str
    summary_ur: str
    schedule: list[ScheduleDay]


class EffectiveExcludedSku(PantrySkuMeta):
    source: Literal["checkbox", "text", "checkbox_and_text"]


class PackLine(StrictModel):
    label: str
    pack_size: int = Field(gt=0)
    packs_count: int = Field(gt=0)
    price_pkr: int = Field(gt=0)
    line_total_pkr: int = Field(ge=0)
    price_source: str = "store_estimate"


class ShoppingItem(StrictModel):
    sku_id: str
    name_en: str
    name_ur: str
    required_qty: float = Field(ge=0)
    unit: Literal["g", "ml", "pcs"]
    selected_qty: int = Field(gt=0)
    pack_label: str
    packs: list[PackLine]
    line_total_pkr: int = Field(ge=0)
    tolerance_applied: bool
    price_source: str = "store_estimate"


class StoreRank(StrictModel):
    rank: int = Field(ge=1)
    store_id: str
    name_en: str
    name_ur: str
    store_url: str
    estimated_delivery_mins: int = Field(ge=0)
    delivery_available: bool = True
    purchaseable: bool = True
    availability_notice: str | None = None
    items_subtotal_pkr: int = Field(ge=0)
    delivery_fee_pkr: int = Field(ge=0)
    total_cost_pkr: int = Field(ge=0)
    budget_delta_pkr: int
    items: list[ShoppingItem]


class GovRatesMeta(StrictModel):
    last_synced_at: str | None
    usc_status: str
    usc_last_success_at: str | None
    usc_rates_count: int = Field(ge=0)
    pbs_status: str
    pbs_week_ended_on: str | None
    pbs_last_success_at: str | None
    pbs_rates_count: int = Field(ge=0)
    notice_en: str
    notice_ur: str


class BestValueMixStop(StrictModel):
    channel: Literal["local_karyana", "supermarket"]
    name: str
    address: str
    distance_km: float = Field(ge=0)
    maps_url: str
    subtotal_pkr: int = Field(ge=0)
    items: list[ShoppingItem]


class BestValueMix(StrictModel):
    total_mix_cost_pkr: int | None = Field(default=None, ge=0)
    savings_vs_best_single_store_pkr: int | None = None
    is_complete: bool
    unpriced_items: list[PantrySkuMeta]
    stops: list[BestValueMixStop]


class SuggestedSwap(StrictModel):
    day: int = Field(ge=1, le=14)
    slot: Literal["lunch", "dinner"]
    remove_recipe_id: str
    add_recipe_id: str
    estimated_savings_pkr: int = Field(ge=1)


class BachatAdvisor(StrictModel):
    triggered: bool
    tip_en: str
    tip_ur: str
    suggested_swap: SuggestedSwap | None


class PlanResponse(StrictModel):
    catalog_notice: str
    budget_pkr: int
    days: int
    headcount: int
    meals_per_day: Literal[2, 3]
    dietary_conditions: list[DietaryCondition]
    disclaimer_en: str
    disclaimer_ur: str
    ai_used: bool
    resolved_zone: ResolvedZone
    meal_plan: MealPlan
    effective_excluded_skus: list[EffectiveExcludedSku]
    cart_items: list[ShoppingItem]
    stores_ranked: list[StoreRank]
    bachat_advisor: BachatAdvisor
    gov_rates_meta: GovRatesMeta
    best_value_mix: BestValueMix | None
