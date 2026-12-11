export type ZoneId =
  | 'F_SECTORS'
  | 'G_SECTORS'
  | 'I_SECTORS'
  | 'E_SECTORS'
  | 'BLUE_AREA'
  | 'DHA_BAHRIA';

export interface PlanRequest {
  budget_pkr: number;
  days: number;
  headcount: number;
  meals_per_day: 2 | 3;
  zone_id: ZoneId | null;
  lat: number | null;
  lng: number | null;
  excluded_sku_ids: string[];
  already_at_home_text: string;
  preferences_text: string;
}

export interface RecalculateRequest {
  budget_pkr: number;
  days: number;
  headcount: number;
  meals_per_day: 2 | 3;
  zone_id: ZoneId;
  excluded_sku_ids: string[];
  schedule: { day: number; meals: { slot: string; recipe_id: string }[] }[];
}

// Response shapes follow the repository handoffs pending the full API contract.
interface LocalizedName {
  name_en: string;
  name_ur: string;
}

interface Zone extends LocalizedName {
  zone_id: ZoneId;
}

interface PantryItem extends LocalizedName {
  sku_id: string;
}

interface Recipe extends LocalizedName {
  recipe_id: string;
  tier: 'economy' | 'mid' | 'treat';
}

export interface PlanResponse {
  resolved_zone: Zone;
  effective_excluded_skus: PantryItem[];
  meal_plan: {
    summary_en: string;
    summary_ur: string;
    schedule: MealDay[];
  };
  stores_ranked: StoreRanking[];
  bachat_advisor: BachatAdvisor;
  ai_used: boolean;
}

export interface StoreRanking extends LocalizedName {
  store_id: string;
  store_url: string;
  rank: number;
  estimated_delivery_mins: number;
  items: StorePackItem[];
  items_subtotal_pkr: number;
  delivery_fee_pkr: number;
  total_cost_pkr: number;
  budget_delta_pkr: number;
}

export interface StorePackItem extends PantryItem {
  required_qty: number;
  unit: 'g' | 'ml' | 'pcs';
  pack_size: number;
  pack_label: string;
  pack_count: number;
  unit_price_pkr: number;
  line_total_pkr: number;
  tolerance_applied: boolean;
}

export interface MealDay {
  day: number;
  meals: MealSlot[];
}

export interface MealSlot extends LocalizedName {
  slot: 'breakfast' | 'lunch' | 'dinner';
  recipe_id: string;
}

export interface BachatAdvisor {
  triggered: boolean;
  tip_en: string;
  tip_ur: string;
  suggested_swap: SuggestedSwap | null;
}

export interface SuggestedSwap {
  day: number;
  slot: MealSlot['slot'];
  remove_recipe_id: string;
  add_recipe_id: string;
  estimated_savings_pkr: number;
}

export interface MetaResponse {
  zones: Zone[];
  pantry_staples: PantryItem[];
  recipes: Recipe[];
}
