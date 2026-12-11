import type {
  BachatAdvisor,
  MealDay,
  MealSlot,
  MetaResponse,
  PlanResponse,
  RecalculateRequest,
  StorePackItem,
  StoreRanking,
  SuggestedSwap,
  ZoneId,
} from '../types/api';

interface Product {
  name_en: string;
  name_ur: string;
  unit: StorePackItem['unit'];
  pack_size: number;
  pack_label: string;
  price: number;
}

const products = {
  cooking_oil: { name_en: 'Cooking Oil', name_ur: 'Pakane ka tel', unit: 'ml', pack_size: 500, pack_label: '500 ml Pouch', price: 285 },
  daal_channa: { name_en: 'Daal Channa', name_ur: 'Daal Channa', unit: 'g', pack_size: 1000, pack_label: '1 kg Pack', price: 310 },
  atta_wheat: { name_en: 'Wheat Flour', name_ur: 'Aata', unit: 'g', pack_size: 1000, pack_label: '1 kg Bag', price: 155 },
  salt: { name_en: 'Salt', name_ur: 'Namak', unit: 'g', pack_size: 800, pack_label: '800 g Pack', price: 75 },
  red_chili: { name_en: 'Red Chili', name_ur: 'Laal Mirch', unit: 'g', pack_size: 50, pack_label: '50 g Pack', price: 65 },
  turmeric: { name_en: 'Turmeric', name_ur: 'Haldi', unit: 'g', pack_size: 50, pack_label: '50 g Pack', price: 80 },
  zeera: { name_en: 'Cumin', name_ur: 'Zeera', unit: 'g', pack_size: 50, pack_label: '50 g Pack', price: 100 },
  garam_masala: { name_en: 'Garam Masala', name_ur: 'Garam Masala', unit: 'g', pack_size: 50, pack_label: '50 g Pack', price: 90 },
  onions: { name_en: 'Onions', name_ur: 'Pyaaz', unit: 'g', pack_size: 1000, pack_label: '1 kg Bag', price: 170 },
  tomatoes: { name_en: 'Tomatoes', name_ur: 'Tamatar', unit: 'g', pack_size: 1000, pack_label: '1 kg Bag', price: 130 },
  ginger_garlic: { name_en: 'Ginger-Garlic Paste', name_ur: 'Adrak Lehsan Paste', unit: 'g', pack_size: 200, pack_label: '200 g Jar', price: 140 },
  potatoes: { name_en: 'Potatoes', name_ur: 'Aloo', unit: 'g', pack_size: 1000, pack_label: '1 kg Bag', price: 150 },
  peas: { name_en: 'Peas', name_ur: 'Matar', unit: 'g', pack_size: 500, pack_label: '500 g Pack', price: 160 },
  daal_masoor: { name_en: 'Red Lentils', name_ur: 'Daal Masoor', unit: 'g', pack_size: 500, pack_label: '500 g Pack', price: 235 },
  daal_mash: { name_en: 'White Lentils', name_ur: 'Daal Mash', unit: 'g', pack_size: 500, pack_label: '500 g Pack', price: 335 },
  spinach: { name_en: 'Spinach', name_ur: 'Palak', unit: 'g', pack_size: 500, pack_label: '500 g Bunch', price: 170 },
  eggs: { name_en: 'Eggs', name_ur: 'Anday', unit: 'pcs', pack_size: 6, pack_label: '6 Egg Carton', price: 220 },
  chicken: { name_en: 'Chicken', name_ur: 'Chicken', unit: 'g', pack_size: 500, pack_label: '500 g Pack', price: 620 },
  white_chickpeas: { name_en: 'White Chickpeas', name_ur: 'Safed Chanay', unit: 'g', pack_size: 500, pack_label: '500 g Pack', price: 270 },
  besan: { name_en: 'Gram Flour', name_ur: 'Besan', unit: 'g', pack_size: 500, pack_label: '500 g Pack', price: 175 },
  yogurt: { name_en: 'Plain Yogurt', name_ur: 'Dahi', unit: 'g', pack_size: 500, pack_label: '500 g Tub', price: 180 },
  basmati_rice: { name_en: 'Basmati Rice', name_ur: 'Basmati Chawal', unit: 'g', pack_size: 1000, pack_label: '1 kg Bag', price: 310 },
  tea_leaves: { name_en: 'Tea Leaves', name_ur: 'Chai Patti', unit: 'g', pack_size: 95, pack_label: '95 g Pack', price: 180 },
  milk_pack: { name_en: 'Milk', name_ur: 'Doodh', unit: 'ml', pack_size: 1000, pack_label: '1 L Carton', price: 310 },
  sugar: { name_en: 'Sugar', name_ur: 'Cheeni', unit: 'g', pack_size: 1000, pack_label: '1 kg Bag', price: 165 },
} satisfies Record<string, Product>;

type SkuId = keyof typeof products;
type Ingredients = Partial<Record<SkuId, number>>;
type Recipe = MetaResponse['recipes'][number] & { ingredients: Ingredients };

const pantrySkuIds: SkuId[] = [
  'atta_wheat', 'cooking_oil', 'salt', 'red_chili', 'turmeric', 'zeera',
  'garam_masala', 'onions', 'tomatoes', 'ginger_garlic',
];

const recipes: Recipe[] = [
  { recipe_id: 'daal_channa', name_en: 'Daal Channa', name_ur: 'Daal Channa', tier: 'economy', ingredients: { daal_channa: 65 } },
  { recipe_id: 'daal_masoor', name_en: 'Masoor Lentils', name_ur: 'Daal Masoor', tier: 'economy', ingredients: { daal_masoor: 65 } },
  { recipe_id: 'daal_mash', name_en: 'Mash Lentils', name_ur: 'Daal Mash', tier: 'economy', ingredients: { daal_mash: 65 } },
  { recipe_id: 'aloo_mutter', name_en: 'Potatoes and Peas', name_ur: 'Aloo Matar', tier: 'economy', ingredients: { potatoes: 90, peas: 60 } },
  { recipe_id: 'aloo_palak', name_en: 'Potatoes and Spinach', name_ur: 'Aloo Palak', tier: 'economy', ingredients: { potatoes: 65, spinach: 100 } },
  { recipe_id: 'kadhi_pakora', name_en: 'Kadhi Pakora', name_ur: 'Kadhi Pakora', tier: 'economy', ingredients: { besan: 55, yogurt: 100 } },
  { recipe_id: 'white_chanay', name_en: 'White Chickpea Curry', name_ur: 'Safed Chanay', tier: 'economy', ingredients: { white_chickpeas: 70 } },
  { recipe_id: 'anda_chana', name_en: 'Egg and Chickpea Curry', name_ur: 'Anda Chana', tier: 'mid', ingredients: { eggs: 1, white_chickpeas: 55 } },
  { recipe_id: 'aloo_anday', name_en: 'Potato and Egg Curry', name_ur: 'Aloo Anday', tier: 'mid', ingredients: { eggs: 1, potatoes: 80 } },
  { recipe_id: 'chicken_pulao', name_en: 'Chicken Pulao', name_ur: 'Chicken Pulao', tier: 'mid', ingredients: { chicken: 125, basmati_rice: 100, atta_wheat: 0, cooking_oil: 11.5 } },
  { recipe_id: 'aloo_chicken', name_en: 'Potato and Chicken Curry', name_ur: 'Aloo Chicken', tier: 'mid', ingredients: { chicken: 100, potatoes: 90 } },
  { recipe_id: 'chicken_karahi', name_en: 'Chicken Karahi', name_ur: 'Chicken Karahi', tier: 'treat', ingredients: { chicken: 125 } },
  { recipe_id: 'chicken_qorma', name_en: 'Chicken Qorma', name_ur: 'Chicken Qorma', tier: 'treat', ingredients: { chicken: 150, yogurt: 70 } },
  { recipe_id: 'chicken_handi', name_en: 'Chicken Handi', name_ur: 'Chicken Handi', tier: 'treat', ingredients: { chicken: 150, yogurt: 60 } },
  { recipe_id: 'chicken_nihari', name_en: 'Chicken Nihari', name_ur: 'Chicken Nihari', tier: 'treat', ingredients: { chicken: 150, atta_wheat: 135 } },
];

const breakfast = {
  recipe_id: 'breakfast_staples',
  name_en: 'Egg, Roti and Chai',
  name_ur: 'Anda, Roti aur Chai',
  ingredients: { eggs: 1, atta_wheat: 90, tea_leaves: 4, milk_pack: 80, sugar: 10, cooking_oil: 10 },
};

const dinnerAndLunchStaples: Ingredients = {
  cooking_oil: 14,
  atta_wheat: 120,
  onions: 25,
  tomatoes: 15,
  ginger_garlic: 4,
  salt: 1,
  red_chili: 0.5,
  turmeric: 0.5,
  zeera: 0.5,
  garam_masala: 0.5,
};

function productName(sku_id: SkuId): MetaResponse['pantry_staples'][number] {
  const { name_en, name_ur } = products[sku_id];
  return { sku_id, name_en, name_ur };
}

export const MOCK_META_RESPONSE: MetaResponse = {
  zones: [
    { zone_id: 'F_SECTORS', name_en: 'F-Sectors', name_ur: 'F-Sectors' },
    { zone_id: 'G_SECTORS', name_en: 'G-Sectors', name_ur: 'G-Sectors' },
    { zone_id: 'I_SECTORS', name_en: 'I-Sectors', name_ur: 'I-Sectors' },
    { zone_id: 'E_SECTORS', name_en: 'E-Sectors', name_ur: 'E-Sectors' },
    { zone_id: 'BLUE_AREA', name_en: 'Blue Area', name_ur: 'Blue Area' },
    { zone_id: 'DHA_BAHRIA', name_en: 'DHA / Bahria', name_ur: 'DHA / Bahria' },
  ],
  pantry_staples: pantrySkuIds.map(productName),
  recipes: recipes.map(({ recipe_id, name_en, name_ur, tier }) => ({ recipe_id, name_en, name_ur, tier })),
};

const stores = [
  { store_id: 'imtiaz', name_en: 'Imtiaz Super Market (Islamabad)', name_ur: 'Imtiaz Super Market (Islamabad)', store_url: 'https://imtiaz.com.pk/', estimated_delivery_mins: 55, pricePercent: 100, deliveryFee: 150 },
  { store_id: 'metro', name_en: 'Metro Online', name_ur: 'Metro Online', store_url: 'https://www.metro-online.pk/', estimated_delivery_mins: 75, pricePercent: 104, deliveryFee: 180 },
  { store_id: 'alfatah', name_en: 'Al-Fatah', name_ur: 'Al-Fatah', store_url: 'https://alfatah.pk/', estimated_delivery_mins: 65, pricePercent: 108, deliveryFee: 220 },
  { store_id: 'kravemart', name_en: 'Krave Mart', name_ur: 'Krave Mart', store_url: 'https://kravemart.com/', estimated_delivery_mins: 35, pricePercent: 115, deliveryFee: 95 },
  { store_id: 'pandamart', name_en: 'pandamart', name_ur: 'pandamart', store_url: 'https://www.foodpanda.pk/', estimated_delivery_mins: 30, pricePercent: 119, deliveryFee: 120 },
];

const zoneDeliverySurcharges: Record<ZoneId, number> = {
  F_SECTORS: 20,
  G_SECTORS: 0,
  I_SECTORS: 30,
  E_SECTORS: 45,
  BLUE_AREA: 10,
  DHA_BAHRIA: 100,
};

const menu: readonly (readonly [lunch: string, dinner: string])[] = [
  ['daal_channa', 'aloo_mutter'],
  ['daal_masoor', 'aloo_palak'],
  ['aloo_anday', 'chicken_karahi'],
  ['white_chanay', 'anda_chana'],
  ['kadhi_pakora', 'chicken_pulao'],
  ['daal_mash', 'aloo_chicken'],
  ['aloo_mutter', 'chicken_qorma'],
  ['daal_masoor', 'chicken_handi'],
  ['white_chanay', 'chicken_nihari'],
];

export function createMockSchedule(days: number, mealsPerDay: 2 | 3): RecalculateRequest['schedule'] {
  return Array.from({ length: days }, (_, index) => {
    const [lunch, dinner] = menu[index % menu.length];
    const meals = [
      { slot: 'lunch', recipe_id: lunch },
      { slot: 'dinner', recipe_id: dinner },
    ];
    if (mealsPerDay === 3) {
      meals.unshift({ slot: 'breakfast', recipe_id: breakfast.recipe_id });
    }
    return { day: index + 1, meals };
  });
}

function findRecipe(recipeId: string) {
  const recipe = recipes.find(({ recipe_id }) => recipe_id === recipeId);
  if (!recipe) {
    throw new Error(`Unknown mock recipe: ${recipeId}`);
  }
  return recipe;
}

function localizeMeal({ slot, recipe_id }: RecalculateRequest['schedule'][number]['meals'][number]): MealSlot {
  if (slot !== 'breakfast' && slot !== 'lunch' && slot !== 'dinner') {
    throw new Error(`Unknown mock meal slot: ${slot}`);
  }
  const { name_en, name_ur } = recipe_id === breakfast.recipe_id ? breakfast : findRecipe(recipe_id);
  return { slot, recipe_id, name_en, name_ur };
}

const skuIds = Object.keys(products) as SkuId[];

function rankStores(req: RecalculateRequest, schedule: MealDay[]): StoreRanking[] {
  const exclusions = new Set(req.excluded_sku_ids);
  const quantities: Ingredients = {};
  for (const { meals } of schedule) {
    for (const { recipe_id } of meals) {
      const ingredients = recipe_id === breakfast.recipe_id
        ? breakfast.ingredients
        : { ...dinnerAndLunchStaples, ...findRecipe(recipe_id).ingredients };

      for (const [skuId, quantity] of Object.entries(ingredients) as [SkuId, number][]) {
        quantities[skuId] = (quantities[skuId] ?? 0) + quantity * req.headcount;
      }
    }
  }

  const groceryPacks = skuIds.flatMap((skuId) => {
    const required_qty = quantities[skuId] ?? 0;
    if (required_qty === 0 || exclusions.has(skuId)) {
      return [];
    }

    const { pack_size, pack_label, unit, price } = products[skuId];
    const pack_count = Math.ceil((required_qty * 100) / (pack_size * 115));
    return [{
      ...productName(skuId), required_qty, pack_size, pack_label, pack_count, unit, price,
      tolerance_applied: required_qty > pack_size * pack_count,
    }];
  });

  return stores.map(({ pricePercent, deliveryFee, ...store }) => {
    const items: StorePackItem[] = groceryPacks.map(({ price, ...pack }) => {
      const unit_price_pkr = Math.round(price * pricePercent / 100);
      return { ...pack, unit_price_pkr, line_total_pkr: unit_price_pkr * pack.pack_count };
    });
    const items_subtotal_pkr = items.reduce((subtotal, item) => subtotal + item.line_total_pkr, 0);
    const delivery_fee_pkr = deliveryFee + zoneDeliverySurcharges[req.zone_id];
    const total_cost_pkr = items_subtotal_pkr + delivery_fee_pkr;
    return {
      ...store, items, items_subtotal_pkr, delivery_fee_pkr, total_cost_pkr,
      budget_delta_pkr: req.budget_pkr - total_cost_pkr,
    };
  }).sort((a, b) => (a.total_cost_pkr - b.total_cost_pkr) || (a.estimated_delivery_mins - b.estimated_delivery_mins))
    .map((store, index) => ({ ...store, rank: index + 1 }));
}

type MockSuggestedSwap = SuggestedSwap & {
  remove_name_en: string;
  remove_name_ur: string;
  add_name_en: string;
  add_name_ur: string;
};

function adviseBachat(req: RecalculateRequest, schedule: MealDay[], cheapest: StoreRanking): BachatAdvisor {
  if (cheapest.budget_delta_pkr >= 0) {
    return { triggered: false, tip_en: '', tip_ur: '', suggested_swap: null };
  }

  const day = schedule.find(({ meals }) => meals.some(({ recipe_id }) => recipe_id === 'chicken_karahi'));
  const meal = day?.meals.find(({ recipe_id }) => recipe_id === 'chicken_karahi');
  if (day && meal) {
    const replacement = localizeMeal({ slot: meal.slot, recipe_id: 'daal_channa' });
    const alternative = schedule.map((entry) => entry === day
      ? { ...entry, meals: entry.meals.map((current) => current === meal ? replacement : current) }
      : entry);
    const repricedStore = rankStores(req, alternative).find(({ store_id }) => store_id === cheapest.store_id);
    const estimated_savings_pkr = cheapest.total_cost_pkr - (repricedStore?.total_cost_pkr ?? cheapest.total_cost_pkr);
    if (estimated_savings_pkr > 0) {
      const swap: MockSuggestedSwap = {
        day: day.day,
        slot: meal.slot,
        remove_recipe_id: meal.recipe_id,
        add_recipe_id: replacement.recipe_id,
        remove_name_en: meal.name_en,
        remove_name_ur: meal.name_ur,
        add_name_en: replacement.name_en,
        add_name_ur: replacement.name_ur,
        estimated_savings_pkr,
      };
      return {
        triggered: true,
        tip_en: 'Swap Chicken Karahi for Daal Channa to lower your grocery bill.',
        tip_ur: 'Rashan ka kharcha kam karne ke liye Chicken Karahi ki jagah Daal Channa banayein.',
        suggested_swap: swap,
      };
    }
  }

  return {
    triggered: true,
    tip_en: 'Check which ingredients you already have at home to lower the total.',
    tip_ur: 'Kharcha kam karne ke liye ghar mein maujood cheezein list se hatayein.',
    suggested_swap: null,
  };
}

export function calculateMockPlan(req: RecalculateRequest): PlanResponse {
  const zone = MOCK_META_RESPONSE.zones.find(({ zone_id }) => zone_id === req.zone_id);
  if (!zone) {
    throw new Error(`Unknown mock zone: ${req.zone_id}`);
  }

  const schedule = req.schedule.map(({ day, meals }) => ({ day, meals: meals.map(localizeMeal) }));
  const stores_ranked = rankStores(req, schedule);
  const excludedIds = new Set(req.excluded_sku_ids);

  return {
    resolved_zone: { ...zone },
    effective_excluded_skus: skuIds.filter((skuId) => excludedIds.has(skuId)).map(productName),
    meal_plan: {
      summary_en: `A ${req.days}-day Pakistani meal plan with ${req.meals_per_day} meals per day for ${req.headcount}.`,
      summary_ur: `${req.headcount} logon ke liye ${req.days} din ka Pakistani khanay ka plan, roz ${req.meals_per_day} waqt ka khana.`,
      schedule,
    },
    stores_ranked,
    bachat_advisor: adviseBachat(req, schedule, stores_ranked[0]),
    ai_used: false,
  };
}

export const MOCK_PLAN_RESPONSE: PlanResponse = calculateMockPlan({
  budget_pkr: 5000,
  days: 5,
  headcount: 4,
  meals_per_day: 2,
  zone_id: 'G_SECTORS',
  excluded_sku_ids: ['salt', 'turmeric'],
  schedule: createMockSchedule(5, 2),
});
