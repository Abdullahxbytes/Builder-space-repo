import type {
  BachatAdvisor,
  Dish,
  DietaryCondition,
  EffectiveExcludedSku,
  MealDay,
  MealSlot,
  MetaResponse,
  PackLine,
  PlanRequest,
  PlanResponse,
  RecalculateRequest,
  ShoppingItem,
  StoreRanking,
  Zone,
  ZoneId,
} from '../types/api';

interface MockProduct {
  sku_id: string;
  name_en: string;
  name_ur: string;
  unit: ShoppingItem['unit'];
  pantry_staple: boolean;
  pack_size: number;
  pack_label: string;
  price_pkr: number;
  keywords: string[];
}

const products = [
  { sku_id: 'atta_wheat', name_en: 'Wheat Flour (Atta)', name_ur: 'Gandum ka aata', unit: 'g', pantry_staple: true, pack_size: 1000, pack_label: '1 kg bag', price_pkr: 170, keywords: ['atta', 'aata', 'flour'] },
  { sku_id: 'cooking_oil', name_en: 'Cooking Oil', name_ur: 'Pakane ka tail', unit: 'ml', pantry_staple: true, pack_size: 500, pack_label: '500 ml pouch', price_pkr: 285, keywords: ['oil', 'tail', 'tel'] },
  { sku_id: 'ghee', name_en: 'Ghee', name_ur: 'Ghee', unit: 'ml', pantry_staple: true, pack_size: 500, pack_label: '500 ml jar', price_pkr: 470, keywords: ['ghee'] },
  { sku_id: 'eggs', name_en: 'Eggs', name_ur: 'Anday', unit: 'pcs', pantry_staple: false, pack_size: 6, pack_label: '6 egg carton', price_pkr: 220, keywords: ['anda', 'anday', 'eggs'] },
  { sku_id: 'chicken', name_en: 'Chicken', name_ur: 'Murgh', unit: 'g', pantry_staple: false, pack_size: 500, pack_label: '500 g pack', price_pkr: 620, keywords: ['chicken', 'murgh'] },
  { sku_id: 'daal_channa', name_en: 'Chana Daal', name_ur: 'Chana daal', unit: 'g', pantry_staple: false, pack_size: 500, pack_label: '500 g pack', price_pkr: 190, keywords: ['chana daal', 'channa daal'] },
  { sku_id: 'daal_masoor', name_en: 'Masoor Daal', name_ur: 'Masoor daal', unit: 'g', pantry_staple: false, pack_size: 500, pack_label: '500 g pack', price_pkr: 235, keywords: ['masoor daal'] },
  { sku_id: 'daal_mash', name_en: 'Mash Daal', name_ur: 'Mash daal', unit: 'g', pantry_staple: false, pack_size: 500, pack_label: '500 g pack', price_pkr: 335, keywords: ['mash daal', 'maash daal'] },
  { sku_id: 'moong_daal', name_en: 'Moong Daal', name_ur: 'Moong daal', unit: 'g', pantry_staple: false, pack_size: 500, pack_label: '500 g pack', price_pkr: 290, keywords: ['moong daal', 'mung daal'] },
  { sku_id: 'white_chana', name_en: 'White Chickpeas', name_ur: 'Safed chanay', unit: 'g', pantry_staple: false, pack_size: 500, pack_label: '500 g pack', price_pkr: 270, keywords: ['safed chana', 'white chana', 'kabuli chana'] },
  { sku_id: 'basmati_rice', name_en: 'Basmati Rice', name_ur: 'Basmati chawal', unit: 'g', pantry_staple: false, pack_size: 1000, pack_label: '1 kg bag', price_pkr: 310, keywords: ['rice', 'chawal', 'basmati'] },
  { sku_id: 'potatoes', name_en: 'Potatoes', name_ur: 'Aloo', unit: 'g', pantry_staple: true, pack_size: 1000, pack_label: '1 kg bag', price_pkr: 150, keywords: ['potato', 'potatoes', 'aloo'] },
  { sku_id: 'onions', name_en: 'Onions', name_ur: 'Piyaz', unit: 'g', pantry_staple: true, pack_size: 1000, pack_label: '1 kg bag', price_pkr: 170, keywords: ['onion', 'onions', 'piyaz', 'pyaz'] },
  { sku_id: 'tomatoes', name_en: 'Tomatoes', name_ur: 'Tamatar', unit: 'g', pantry_staple: true, pack_size: 1000, pack_label: '1 kg bag', price_pkr: 130, keywords: ['tomato', 'tomatoes', 'tamatar'] },
  { sku_id: 'peas', name_en: 'Green Peas', name_ur: 'Matar', unit: 'g', pantry_staple: false, pack_size: 500, pack_label: '500 g pack', price_pkr: 160, keywords: ['peas', 'matar'] },
  { sku_id: 'spinach', name_en: 'Spinach', name_ur: 'Palak', unit: 'g', pantry_staple: false, pack_size: 500, pack_label: '500 g bunch', price_pkr: 170, keywords: ['spinach', 'palak'] },
  { sku_id: 'yogurt', name_en: 'Yogurt', name_ur: 'Dahi', unit: 'g', pantry_staple: false, pack_size: 500, pack_label: '500 g tub', price_pkr: 180, keywords: ['yogurt', 'dahi'] },
  { sku_id: 'gram_flour', name_en: 'Gram Flour', name_ur: 'Besan', unit: 'g', pantry_staple: false, pack_size: 500, pack_label: '500 g pack', price_pkr: 175, keywords: ['gram flour', 'besan'] },
  { sku_id: 'milk_pack', name_en: 'Milk', name_ur: 'Doodh', unit: 'ml', pantry_staple: false, pack_size: 1000, pack_label: '1 L carton', price_pkr: 310, keywords: ['milk', 'doodh'] },
  { sku_id: 'tea_leaves', name_en: 'Tea Leaves', name_ur: 'Chai patti', unit: 'g', pantry_staple: false, pack_size: 95, pack_label: '95 g pack', price_pkr: 180, keywords: ['tea leaves', 'chai patti', 'tea'] },
  { sku_id: 'sugar', name_en: 'Sugar', name_ur: 'Cheeni', unit: 'g', pantry_staple: true, pack_size: 1000, pack_label: '1 kg bag', price_pkr: 165, keywords: ['sugar', 'cheeni', 'chini'] },
  { sku_id: 'salt', name_en: 'Salt', name_ur: 'Namak', unit: 'g', pantry_staple: true, pack_size: 800, pack_label: '800 g pack', price_pkr: 75, keywords: ['salt', 'namak'] },
  { sku_id: 'red_chili', name_en: 'Red Chili Powder', name_ur: 'Lal mirch powder', unit: 'g', pantry_staple: true, pack_size: 50, pack_label: '50 g pack', price_pkr: 65, keywords: ['red chili', 'red chilli', 'lal mirch'] },
  { sku_id: 'turmeric', name_en: 'Turmeric', name_ur: 'Haldi', unit: 'g', pantry_staple: true, pack_size: 50, pack_label: '50 g pack', price_pkr: 80, keywords: ['turmeric', 'haldi'] },
  { sku_id: 'cumin', name_en: 'Cumin', name_ur: 'Zeera', unit: 'g', pantry_staple: true, pack_size: 50, pack_label: '50 g pack', price_pkr: 100, keywords: ['cumin', 'zeera', 'jeera'] },
  { sku_id: 'coriander_powder', name_en: 'Coriander Powder', name_ur: 'Dhania powder', unit: 'g', pantry_staple: true, pack_size: 50, pack_label: '50 g pack', price_pkr: 80, keywords: ['coriander powder', 'dhania powder', 'dhaniya powder'] },
  { sku_id: 'garam_masala', name_en: 'Garam Masala', name_ur: 'Garam masala', unit: 'g', pantry_staple: true, pack_size: 50, pack_label: '50 g pack', price_pkr: 90, keywords: ['garam masala'] },
  { sku_id: 'ginger_garlic', name_en: 'Ginger and Garlic', name_ur: 'Adrak aur lehsan', unit: 'g', pantry_staple: true, pack_size: 200, pack_label: '200 g pack', price_pkr: 140, keywords: ['ginger garlic', 'adrak lehsan', 'adrak lahsan', 'ginger', 'garlic'] },
  { sku_id: 'green_chili', name_en: 'Green Chili', name_ur: 'Hari mirch', unit: 'g', pantry_staple: true, pack_size: 100, pack_label: '100 g pack', price_pkr: 90, keywords: ['green chili', 'green chilli', 'hari mirch'] },
  { sku_id: 'lemon', name_en: 'Lemon', name_ur: 'Nimbu', unit: 'pcs', pantry_staple: false, pack_size: 4, pack_label: '4 lemons', price_pkr: 80, keywords: ['lemon', 'nimbu'] },
  { sku_id: 'coriander_leaves', name_en: 'Fresh Coriander', name_ur: 'Hara dhania', unit: 'g', pantry_staple: false, pack_size: 100, pack_label: '100 g bunch', price_pkr: 60, keywords: ['fresh coriander', 'coriander leaves', 'hara dhania'] },
  { sku_id: 'whole_spices', name_en: 'Whole Spices', name_ur: 'Sabut garam masala', unit: 'g', pantry_staple: true, pack_size: 50, pack_label: '50 g pack', price_pkr: 110, keywords: ['whole spices', 'sabut garam masala'] },
  { sku_id: 'bread', name_en: 'Sliced Bread', name_ur: 'Double roti', unit: 'pcs', pantry_staple: false, pack_size: 1, pack_label: '1 loaf', price_pkr: 130, keywords: ['bread', 'double roti'] },
] as const satisfies readonly MockProduct[];

type SkuId = typeof products[number]['sku_id'];
type Ingredients = Partial<Record<SkuId, number>>;
type RecipeRow = Dish & { ingredients: Ingredients };
const productById = Object.fromEntries(products.map((product) => [product.sku_id, product])) as unknown as Record<SkuId, MockProduct>;

const recipes: RecipeRow[] = [
  { recipe_id: 'daal_channa', name_en: 'Chana Daal', name_ur: 'Chana daal', tier: 'economy', ingredients: { daal_channa: 65 } },
  { recipe_id: 'daal_masoor', name_en: 'Masoor Daal', name_ur: 'Masoor daal', tier: 'economy', ingredients: { daal_masoor: 65 } },
  { recipe_id: 'daal_mash', name_en: 'Mash Daal', name_ur: 'Mash daal', tier: 'economy', ingredients: { daal_mash: 65 } },
  { recipe_id: 'aloo_mutter', name_en: 'Potato and Peas', name_ur: 'Aloo matar', tier: 'economy', ingredients: { potatoes: 90, peas: 60 } },
  { recipe_id: 'aloo_palak', name_en: 'Potato and Spinach', name_ur: 'Aloo palak', tier: 'economy', ingredients: { potatoes: 65, spinach: 100 } },
  { recipe_id: 'kadhi_pakora', name_en: 'Kadhi Pakora', name_ur: 'Kadhi pakora', tier: 'economy', ingredients: { gram_flour: 55, yogurt: 100 } },
  { recipe_id: 'white_chanay', name_en: 'White Chickpea Curry', name_ur: 'Safed chanay', tier: 'economy', ingredients: { white_chana: 70 } },
  { recipe_id: 'anda_chana', name_en: 'Egg and Chickpea Curry', name_ur: 'Anda chanay', tier: 'mid', ingredients: { eggs: 1, white_chana: 55 } },
  { recipe_id: 'aloo_anday', name_en: 'Potato and Egg Curry', name_ur: 'Aloo anday', tier: 'mid', ingredients: { eggs: 1, potatoes: 80 } },
  { recipe_id: 'chicken_pulao', name_en: 'Chicken Pulao', name_ur: 'Murgh pulao', tier: 'mid', ingredients: { chicken: 125, basmati_rice: 100, cooking_oil: 11.5 } },
  { recipe_id: 'aloo_chicken', name_en: 'Chicken and Potato Curry', name_ur: 'Aloo murgh', tier: 'mid', ingredients: { chicken: 100, potatoes: 90 } },
  { recipe_id: 'chicken_karahi', name_en: 'Chicken Karahi', name_ur: 'Chicken karahi', tier: 'treat', ingredients: { chicken: 125 } },
  { recipe_id: 'chicken_qorma', name_en: 'Chicken Qorma', name_ur: 'Chicken qorma', tier: 'treat', ingredients: { chicken: 150, yogurt: 70 } },
  { recipe_id: 'chicken_handi', name_en: 'Chicken Handi', name_ur: 'Chicken handi', tier: 'treat', ingredients: { chicken: 150, yogurt: 60 } },
  { recipe_id: 'chicken_nihari', name_en: 'Chicken Nihari', name_ur: 'Chicken nihari', tier: 'treat', ingredients: { chicken: 150, atta_wheat: 135 } },
];

const breakfast = {
  recipe_id: 'breakfast_staples',
  name_en: 'Egg, Roti and Chai',
  name_ur: 'Anda, roti aur chai',
  ingredients: { eggs: 1, atta_wheat: 90, tea_leaves: 4, milk_pack: 80, sugar: 10, cooking_oil: 10 },
};

const everydayIngredients: Ingredients = {
  cooking_oil: 14, atta_wheat: 120, onions: 25, tomatoes: 15, ginger_garlic: 4,
  salt: 1, red_chili: 0.5, turmeric: 0.5, cumin: 0.5, garam_masala: 0.5,
};

const zones: Zone[] = [
  { zone_id: 'F_SECTORS', name_en: 'F Sectors', name_ur: 'F sectors', sectors: ['F-6', 'F-7', 'F-8', 'F-10', 'F-11'] },
  { zone_id: 'G_SECTORS', name_en: 'G Sectors', name_ur: 'G sectors', sectors: ['G-6', 'G-7', 'G-8', 'G-9', 'G-10', 'G-11'] },
  { zone_id: 'I_SECTORS', name_en: 'I Sectors', name_ur: 'I sectors', sectors: ['I-8', 'I-9', 'I-10'] },
  { zone_id: 'E_SECTORS', name_en: 'E Sectors', name_ur: 'E sectors', sectors: ['E-7', 'E-11'] },
  { zone_id: 'BLUE_AREA', name_en: 'Blue Area', name_ur: 'Blue area', sectors: ['Blue Area', 'F-8 Markaz', 'G-8 Markaz'] },
  { zone_id: 'DHA_BAHRIA', name_en: 'DHA and Bahria Town', name_ur: 'DHA aur Bahria Town', sectors: ['DHA Phase 1-5', 'Bahria Town Phase 1-8'] },
];

const zoneCenters: Record<ZoneId, { lat: number; lng: number }> = {
  F_SECTORS: { lat: 33.729, lng: 73.075 },
  G_SECTORS: { lat: 33.707, lng: 73.055 },
  I_SECTORS: { lat: 33.667, lng: 73.085 },
  E_SECTORS: { lat: 33.715, lng: 73.13 },
  BLUE_AREA: { lat: 33.718, lng: 73.073 },
  DHA_BAHRIA: { lat: 33.525, lng: 73.12 },
};

const stores = [
  { store_id: 'imtiaz', name_en: 'Imtiaz Super Market', name_ur: 'Imtiaz Super Market', store_url: 'https://shop.imtiaz.com.pk/catalog/home', estimated_delivery_mins: 90, price_percent: 100, threshold: 3500, fees: { F_SECTORS: 150, G_SECTORS: 150, I_SECTORS: 220, E_SECTORS: 180, BLUE_AREA: 120, DHA_BAHRIA: 300 } },
  { store_id: 'metro', name_en: 'Metro Online', name_ur: 'Metro Online', store_url: 'https://www.metro-online.pk/', estimated_delivery_mins: 75, price_percent: 104, threshold: 5000, fees: { F_SECTORS: 180, G_SECTORS: 180, I_SECTORS: 180, E_SECTORS: 230, BLUE_AREA: 150, DHA_BAHRIA: 350 } },
  { store_id: 'alfatah', name_en: 'Al-Fatah', name_ur: 'Al-Fatah', store_url: 'https://alfatah.pk/', estimated_delivery_mins: 65, price_percent: 108, threshold: 4000, fees: { F_SECTORS: 220, G_SECTORS: 220, I_SECTORS: 300, E_SECTORS: 180, BLUE_AREA: 120, DHA_BAHRIA: 320 } },
  { store_id: 'kravemart', name_en: 'Krave Mart', name_ur: 'Krave Mart', store_url: 'https://kravemart.com/', estimated_delivery_mins: 35, price_percent: 115, threshold: 2500, fees: { F_SECTORS: 95, G_SECTORS: 95, I_SECTORS: 150, E_SECTORS: 180, BLUE_AREA: 90, DHA_BAHRIA: 280 } },
  { store_id: 'pandamart', name_en: 'pandamart', name_ur: 'pandamart', store_url: 'https://www.foodpanda.pk/', estimated_delivery_mins: 30, price_percent: 119, threshold: 3000, fees: { F_SECTORS: 120, G_SECTORS: 120, I_SECTORS: 190, E_SECTORS: 210, BLUE_AREA: 95, DHA_BAHRIA: 300 } },
] satisfies { store_id: string; name_en: string; name_ur: string; store_url: string; estimated_delivery_mins: number; price_percent: number; threshold: number; fees: Record<ZoneId, number> }[];

export const MOCK_META_RESPONSE: MetaResponse = {
  dish_catalog: recipes.map(({ ingredients: _ingredients, ...dish }) => dish),
  pantry_staples: products.filter(({ pantry_staple }) => pantry_staple)
    .map(({ sku_id }) => productName(sku_id as SkuId)),
  zones,
  slots_per_day: ['breakfast', 'lunch', 'dinner'],
  dietary_options: [
    { condition_id: 'high_bp', name_en: 'High Blood Pressure (Low Salt & Oil)', name_ur: 'High BP ke Mareez' },
    { condition_id: 'low_bp', name_en: 'Low Blood Pressure (Steady Energy & Hydration)', name_ur: 'Low BP ke Mareez' },
    { condition_id: 'diabetic_friendly', name_en: 'Diabetic-Friendly', name_ur: 'Sugar ke Mareez' },
    { condition_id: 'no_eggs', name_en: 'Egg Allergy / No Eggs', name_ur: 'Anday se Parhez' },
    { condition_id: 'no_dairy', name_en: 'Dairy / Lactose-Free', name_ur: 'Doodh aur Dahi se Parhez' },
    { condition_id: 'gluten_free', name_en: 'Gluten / Wheat-Free', name_ur: 'Gandum / Aata se Parhez' },
    { condition_id: 'low_uric_acid', name_en: 'Low Uric Acid / Gout-Friendly', name_ur: 'Uric Acid se Parhez' },
    { condition_id: 'vegetarian', name_en: 'Vegetarian (No Chicken/Meat)', name_ur: 'Sabzi Khor (Chicken/Gosht Nahi)' },
    { condition_id: 'low_spice_gerd', name_en: 'Mild Spice / Acidity-Friendly', name_ur: 'Kam Mirch / Maiday ki Tezabiyat' },
  ],
};

const menu: readonly (readonly [lunch: string, dinner: string])[] = [
  ['daal_channa', 'aloo_mutter'], ['daal_masoor', 'aloo_palak'], ['aloo_anday', 'chicken_karahi'],
  ['white_chanay', 'anda_chana'], ['kadhi_pakora', 'chicken_pulao'], ['daal_mash', 'aloo_chicken'],
  ['aloo_mutter', 'chicken_qorma'], ['daal_masoor', 'chicken_handi'], ['white_chanay', 'chicken_nihari'],
];

export function createMockSchedule(days: number, mealsPerDay: 2 | 3): RecalculateRequest['schedule'] {
  return Array.from({ length: days }, (_, index) => {
    const [lunch, dinner] = menu[index % menu.length];
    const meals: RecalculateRequest['schedule'][number]['meals'] = [
      { slot: 'lunch' as const, recipe_id: lunch },
      { slot: 'dinner' as const, recipe_id: dinner },
    ];
    if (mealsPerDay === 3) meals.unshift({ slot: 'breakfast', recipe_id: breakfast.recipe_id });
    return { day: index + 1, meals };
  });
}

function productName(skuId: SkuId) {
  const { name_en, name_ur } = productById[skuId];
  return { sku_id: skuId, name_en, name_ur };
}

function findRecipe(recipeId: string): RecipeRow {
  const recipe = recipes.find(({ recipe_id }) => recipe_id === recipeId);
  if (!recipe) throw new Error(`Unknown mock recipe: ${recipeId}`);
  return recipe;
}

function localizeMeal(meal: RecalculateRequest['schedule'][number]['meals'][number]): MealSlot {
  const dish = meal.recipe_id === breakfast.recipe_id ? breakfast : findRecipe(meal.recipe_id);
  return { slot: meal.slot, recipe_id: meal.recipe_id, name_en: dish.name_en, name_ur: dish.name_ur };
}

interface MockPlanInput {
  budget_pkr: number;
  days: number;
  headcount: number;
  meals_per_day: 2 | 3;
  dietary_conditions: DietaryCondition[];
  zone_id: ZoneId;
  excluded_sku_ids: string[];
  checked_sku_ids?: string[];
  text_excluded_sku_ids?: string[];
  schedule: RecalculateRequest['schedule'];
  matched_by?: 'manual' | 'gps_nearest';
}

function priceStore(req: MockPlanInput, schedule: MealDay[], store: typeof stores[number]): StoreRanking {
  const quantities: Partial<Record<SkuId, number>> = {};
  for (const { meals } of schedule) {
    for (const meal of meals) {
      const ingredients = meal.recipe_id === breakfast.recipe_id
        ? breakfast.ingredients
        : { ...everydayIngredients, ...findRecipe(meal.recipe_id).ingredients };
      for (const [skuId, quantity] of Object.entries(ingredients) as [SkuId, number][]) {
        quantities[skuId] = (quantities[skuId] ?? 0) + quantity * req.headcount;
      }
    }
  }

  const excluded = new Set(req.excluded_sku_ids);
  const items: ShoppingItem[] = (Object.keys(productById) as SkuId[]).flatMap((skuId) => {
    const required_qty = quantities[skuId] ?? 0;
    if (!required_qty || excluded.has(skuId)) return [];
    const product = productById[skuId];
    const packs_count = Math.max(1, Math.ceil(required_qty / (product.pack_size * 1.15)));
    const selected_qty = packs_count * product.pack_size;
    const price_pkr = Math.round(product.price_pkr * store.price_percent / 100);
    const packs: PackLine[] = [{
      label: product.pack_label,
      pack_size: product.pack_size,
      packs_count,
      price_pkr,
      line_total_pkr: price_pkr * packs_count,
    }];
    return [{
      ...productName(skuId), required_qty, unit: product.unit, selected_qty,
      pack_label: `${product.pack_label} x${packs_count}`,
      packs, line_total_pkr: price_pkr * packs_count,
      tolerance_applied: selected_qty < required_qty,
    }];
  });

  const items_subtotal_pkr = items.reduce((total, item) => total + item.line_total_pkr, 0);
  const delivery_fee_pkr = items_subtotal_pkr >= store.threshold ? 0 : store.fees[req.zone_id];
  return {
    rank: 0,
    store_id: store.store_id,
    name_en: store.name_en,
    name_ur: store.name_ur,
    store_url: store.store_url,
    estimated_delivery_mins: store.estimated_delivery_mins,
    items_subtotal_pkr,
    delivery_fee_pkr,
    total_cost_pkr: items_subtotal_pkr + delivery_fee_pkr,
    budget_delta_pkr: req.budget_pkr - items_subtotal_pkr - delivery_fee_pkr,
    items,
  };
}

function rankStores(req: MockPlanInput, schedule: MealDay[]): StoreRanking[] {
  return stores.map((store) => priceStore(req, schedule, store))
    .sort((a, b) => (a.total_cost_pkr - b.total_cost_pkr) || (a.estimated_delivery_mins - b.estimated_delivery_mins))
    .map((store, index) => ({ ...store, rank: index + 1 }));
}

function adviseBachat(req: MockPlanInput, schedule: MealDay[], cheapest: StoreRanking): BachatAdvisor {
  if (cheapest.total_cost_pkr <= req.budget_pkr) {
    return { triggered: false, tip_en: '', tip_ur: '', suggested_swap: null };
  }

  for (const day of schedule) {
    for (const meal of day.meals) {
      if (meal.slot === 'breakfast') continue;
      for (const recipe of recipes.filter(({ tier }) => tier === 'economy')) {
        if (recipe.recipe_id === meal.recipe_id) continue;
        const candidate = schedule.map((row) => row.day !== day.day ? row : {
          ...row,
          meals: row.meals.map((current) => current.slot === meal.slot
            ? { ...current, ...localizeMeal({ slot: current.slot, recipe_id: recipe.recipe_id }) }
            : current),
        });
        const updated = priceStore(req, candidate, stores.find(({ store_id }) => store_id === cheapest.store_id)!);
        const estimated_savings_pkr = cheapest.total_cost_pkr - updated.total_cost_pkr;
        if (estimated_savings_pkr > 0) {
          return {
            triggered: true,
            tip_en: `Replace ${meal.name_en} with ${recipe.name_en} to save ${formatRupees(estimated_savings_pkr)} at ${cheapest.name_en}.`,
            tip_ur: `${meal.name_ur} ki jagah ${recipe.name_ur} banane se ${cheapest.name_ur} par ${formatRupees(estimated_savings_pkr)} bach sakte hain.`,
            suggested_swap: {
              day: day.day, slot: meal.slot as 'lunch' | 'dinner',
              remove_recipe_id: meal.recipe_id, add_recipe_id: recipe.recipe_id,
              estimated_savings_pkr,
            },
          };
        }
      }
    }
  }

  return {
    triggered: true,
    tip_en: 'Check the pantry list or shorten the plan to bring the total closer to your budget.',
    tip_ur: 'Budget ke qareeb rehne ke liye pantry ki cheezein check karein ya plan ke din kam karein.',
    suggested_swap: null,
  };
}

function formatRupees(amount: number) {
  return `Rs. ${new Intl.NumberFormat('en-PK').format(amount)}`;
}

export function calculateMockPlan(req: MockPlanInput): PlanResponse {
  const zone: Zone | undefined = zones.find(({ zone_id }) => zone_id === req.zone_id);
  if (!zone) throw new Error(`Unknown mock zone: ${req.zone_id}`);
  const schedule = req.schedule.map(({ day, meals }) => ({ day, meals: meals.map(localizeMeal) }));
  const stores_ranked = rankStores(req, schedule);
  const checkboxIds = new Set(req.checked_sku_ids ?? req.excluded_sku_ids);
  const textIds = new Set(req.text_excluded_sku_ids ?? []);
  const effective_excluded_skus: EffectiveExcludedSku[] = [...new Set(req.excluded_sku_ids)].flatMap((skuId) => {
    if (!(skuId in productById)) return [];
    const source = checkboxIds.has(skuId) && textIds.has(skuId)
      ? 'checkbox_and_text'
      : checkboxIds.has(skuId) ? 'checkbox' : 'text';
    return [{ ...productName(skuId as SkuId), source }];
  });
  const bachat_advisor = adviseBachat(req, schedule, stores_ranked[0]);

  return {
    catalog_notice: 'Mock demo prices are illustrative and are not live retailer quotes.',
    budget_pkr: req.budget_pkr,
    days: req.days,
    headcount: req.headcount,
    meals_per_day: req.meals_per_day,
    ai_used: false,
    dietary_conditions: [...req.dietary_conditions],
    disclaimer_en: 'This plan is for general information and is not medical advice. If you have a severe allergy, check product labels and cross-contact warnings. Ask your doctor about diet changes for blood pressure or diabetes.',
    disclaimer_ur: 'Yeh plan aam maloomat ke liye hai, tibbi mashwara nahin. Shadeed allergy ki surat mein product labels aur cross-contact warnings zaroor check karein. Blood pressure ya diabetes ki ghiza mein tabdeeli se pehle apne doctor se mashwara karein.',
    resolved_zone: { ...zone, matched_by: req.matched_by ?? 'manual' },
    meal_plan: {
      summary_en: `A ${req.days}-day Pakistani meal plan for ${req.headcount} people with ${req.meals_per_day} meals each day.`,
      summary_ur: `${req.headcount} logon ke liye ${req.days} din ka Pakistani khanay ka plan, roz ${req.meals_per_day} waqt ka khana.`,
      schedule,
    },
    effective_excluded_skus,
    cart_items: stores_ranked[0].items,
    stores_ranked,
    bachat_advisor,
    best_value_mix: null,
  };
}

function parsePantryText(text: string): string[] {
  const normalized = ` ${text.toLowerCase().replace(/[^\w\s]/g, ' ').replace(/\s+/g, ' ').trim()} `;
  const matched = new Set(products
    .filter((product) => product.keywords.some((keyword) => normalized.includes(` ${keyword} `)))
    .map(({ sku_id }) => sku_id));
  if (normalized.includes(' basic masalay ') || normalized.includes(' basic masala ')
    || normalized.includes(' basic spices ')) {
    const basicSpiceIds: SkuId[] = ['salt', 'red_chili', 'turmeric', 'cumin', 'coriander_powder', 'garam_masala'];
    basicSpiceIds.forEach((skuId) => matched.add(skuId));
  }
  return [...matched];
}

function nearestZone(lat: number, lng: number): ZoneId {
  return Object.entries(zoneCenters).sort(([, a], [, b]) => {
    const distA = (a.lat - lat) ** 2 + (a.lng - lng) ** 2;
    const distB = (b.lat - lat) ** 2 + (b.lng - lng) ** 2;
    return distA - distB;
  })[0][0] as ZoneId;
}

export function generateMockPlan(request: PlanRequest): PlanResponse {
  const textIds = parsePantryText(request.pantry_text || request.already_at_home_text || '');
  const zone_id = request.lat !== null && request.lng !== null
    ? nearestZone(request.lat, request.lng)
    : request.zone_id ?? 'G_SECTORS';
  const excluded_sku_ids = [...new Set([...request.excluded_sku_ids, ...textIds])];
  const plan = calculateMockPlan({
    budget_pkr: request.budget_pkr,
    days: request.days,
    headcount: request.headcount,
    meals_per_day: request.meals_per_day,
    dietary_conditions: request.dietary_conditions,
    zone_id,
    excluded_sku_ids,
    checked_sku_ids: request.excluded_sku_ids,
    text_excluded_sku_ids: textIds,
    matched_by: request.lat !== null && request.lng !== null ? 'gps_nearest' : 'manual',
    schedule: createMockSchedule(request.days, request.meals_per_day),
  });
  plan.resolved_zone.lat = request.lat;
  plan.resolved_zone.lng = request.lng;
  plan.resolved_zone.location_label = request.location_label ?? null;
  return plan;
}

export function recalculateMockPlan(request: RecalculateRequest): PlanResponse {
  const plan = calculateMockPlan({ ...request, days: request.schedule.length });
  plan.resolved_zone.lat = request.lat ?? null;
  plan.resolved_zone.lng = request.lng ?? null;
  plan.resolved_zone.location_label = request.location_label ?? null;
  return plan;
}

export const MOCK_PLAN_RESPONSE = calculateMockPlan({
  budget_pkr: 5000,
  days: 5,
  headcount: 4,
  meals_per_day: 2,
  dietary_conditions: [],
  zone_id: 'G_SECTORS',
  excluded_sku_ids: ['salt', 'turmeric'],
  schedule: createMockSchedule(5, 2),
});
