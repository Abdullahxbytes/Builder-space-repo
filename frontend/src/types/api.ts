export type ZoneId =
  | 'F_SECTORS'
  | 'G_SECTORS'
  | 'I_SECTORS'
  | 'E_SECTORS'
  | 'BLUE_AREA'
  | 'DHA_BAHRIA';

export type MealSlotName = 'breakfast' | 'lunch' | 'dinner';
export type RecipeTier = 'economy' | 'mid' | 'treat';
export type Unit = 'g' | 'ml' | 'pcs';
export type DietaryCondition =
  | 'high_bp'
  | 'low_bp'
  | 'diabetic_friendly'
  | 'no_eggs'
  | 'no_dairy'
  | 'gluten_free'
  | 'low_uric_acid'
  | 'vegetarian'
  | 'low_spice_gerd';

export interface DietaryOption {
  condition_id: DietaryCondition;
  name_en: string;
  name_ur: string;
}

export interface PlanRequest {
  budget_pkr: number;
  days: number;
  headcount: number;
  meals_per_day: 2 | 3;
  zone_id: ZoneId | null;
  lat: number | null;
  lng: number | null;
  location_label?: string | null;
  preferences_text: string;
  dietary_conditions: DietaryCondition[];
  excluded_sku_ids: string[];
  pantry_text: string;
  already_at_home_text?: string;
}

export interface ScheduledMealInput {
  slot: MealSlotName;
  recipe_id: string;
}

export interface ScheduleDayInput {
  day: number;
  meals: ScheduledMealInput[];
}

export interface RecalculateRequest {
  budget_pkr: number;
  headcount: number;
  meals_per_day: 2 | 3;
  zone_id: ZoneId;
  lat?: number | null;
  lng?: number | null;
  location_label?: string | null;
  dietary_conditions: DietaryCondition[];
  excluded_sku_ids: string[];
  schedule: ScheduleDayInput[];
}

export interface LocalizedName {
  name_en: string;
  name_ur: string;
}

export interface Zone extends LocalizedName {
  zone_id: ZoneId;
  sectors: string[];
}

export interface PantryItem extends LocalizedName {
  sku_id: string;
}

export interface Dish extends LocalizedName {
  recipe_id: string;
  tier: RecipeTier;
}

export interface MetaResponse {
  dish_catalog: Dish[];
  pantry_staples: PantryItem[];
  zones: Zone[];
  slots_per_day: MealSlotName[];
  dietary_options: DietaryOption[];
}

export interface ResolvedZone extends Zone {
  matched_by: 'manual' | 'gps_nearest';
  lat?: number | null;
  lng?: number | null;
  location_label?: string | null;
}

export interface LocationSuggestion {
  label: string;
  lat: number;
  lng: number;
}

export interface MealSlot extends LocalizedName {
  slot: MealSlotName;
  recipe_id: string;
}

export interface MealDay {
  day: number;
  meals: MealSlot[];
}

export interface MealPlan {
  summary_en: string;
  summary_ur: string;
  schedule: MealDay[];
}

export interface EffectiveExcludedSku extends PantryItem {
  source: 'checkbox' | 'text' | 'checkbox_and_text';
}

export interface PackLine {
  label: string;
  pack_size: number;
  packs_count: number;
  price_pkr: number;
  line_total_pkr: number;
}

export interface ShoppingItem extends PantryItem {
  required_qty: number;
  unit: Unit;
  selected_qty: number;
  pack_label: string;
  packs: PackLine[];
  line_total_pkr: number;
  tolerance_applied: boolean;
}

export type StorePackItem = ShoppingItem;

export interface StoreRanking extends LocalizedName {
  rank: number;
  store_id: string;
  store_url: string;
  estimated_delivery_mins: number;
  items_subtotal_pkr: number;
  delivery_fee_pkr: number;
  total_cost_pkr: number;
  budget_delta_pkr: number;
  items: ShoppingItem[];
}

export type NearbyStoreChannel = 'local_karyana' | 'supermarket';

export interface BestValueMixStop {
  channel: NearbyStoreChannel;
  name: string;
  address: string;
  distance_km: number;
  maps_url: string;
  subtotal_pkr: number;
  items: ShoppingItem[];
}

export interface BestValueMix {
  total_mix_cost_pkr: number | null;
  savings_vs_best_single_store_pkr: number | null;
  is_complete: boolean;
  unpriced_items: PantryItem[];
  stops: BestValueMixStop[];
}

export interface SuggestedSwap {
  day: number;
  slot: 'lunch' | 'dinner';
  remove_recipe_id: string;
  add_recipe_id: string;
  estimated_savings_pkr: number;
}

export interface BachatAdvisor {
  triggered: boolean;
  tip_en: string;
  tip_ur: string;
  suggested_swap: SuggestedSwap | null;
}

export interface PlanResponse {
  catalog_notice: string;
  budget_pkr: number;
  days: number;
  headcount: number;
  meals_per_day: 2 | 3;
  ai_used: boolean;
  dietary_conditions: DietaryCondition[];
  disclaimer_en: string;
  disclaimer_ur: string;
  resolved_zone: ResolvedZone;
  meal_plan: MealPlan;
  effective_excluded_skus: EffectiveExcludedSku[];
  cart_items: ShoppingItem[];
  stores_ranked: StoreRanking[];
  bachat_advisor: BachatAdvisor;
  best_value_mix: BestValueMix | null;
}
