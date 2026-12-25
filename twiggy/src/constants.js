export const DIETS = [
  { value: "veg", label: "Vegetarian", hint: "No meat, fish or egg", mark: "veg" },
  { value: "eggetarian", label: "Eggetarian", hint: "Vegetarian, plus egg", mark: "egg" },
  { value: "nonveg", label: "Non-vegetarian", hint: "Everything on the menu", mark: "nonveg" },
  { value: "jain", label: "Jain", hint: "Jain-friendly dishes only", mark: "veg" },
];

// Values match the Twiggy dataset exactly.
export const ALLERGENS = [
  { value: "peanut", label: "Peanut" },
  { value: "tree_nut", label: "Tree nut" },
  { value: "dairy", label: "Dairy" },
  { value: "egg", label: "Egg" },
  { value: "gluten", label: "Gluten" },
  { value: "soy", label: "Soy" },
  { value: "shellfish", label: "Shellfish" },
];

export const CITIES = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"];

export const BUDGET_MIN = 100;
export const BUDGET_MAX = 2000;
export const BUDGET_STEP = 50;

export const dietInfo = (value) => DIETS.find((d) => d.value === value) ?? DIETS[0];
export const allergenLabel = (value) =>
  ALLERGENS.find((a) => a.value === value)?.label ?? value;

export function starterPrompts(diet) {
  const base = [
    "Something spicy under ₹300 that arrives in 30 minutes",
    "A light lunch for one",
    "A dessert under ₹150",
  ];
  if (diet === "nonveg") base.splice(1, 0, "Chicken biryani for two");
  if (diet === "jain") base[1] = "A light Jain lunch";
  return base;
}

// Cuisine look: an emoji and a hue for the plate behind each dish.
export const CUISINE_LOOK = {
  "South Indian": { emoji: "🥞", hue: "#f2a33a" },
  Chinese: { emoji: "🥡", hue: "#e4572e" },
  "Street Food": { emoji: "🌯", hue: "#f29e4c" },
  Healthy: { emoji: "🥗", hue: "#5bc47a" },
  "North Indian": { emoji: "🍛", hue: "#d9772b" },
  Seafood: { emoji: "🦐", hue: "#4fa3d1" },
  Biryani: { emoji: "🍚", hue: "#e0b34a" },
  Desserts: { emoji: "🍰", hue: "#e86fa0" },
};
export const cuisineLook = (c) => CUISINE_LOOK[c] ?? { emoji: "🍽️", hue: "#9b8cc0" };

export const SORTS = [
  { value: "relevance", label: "Best match" },
  { value: "rating", label: "Top rated" },
  { value: "price_asc", label: "Price: low to high" },
  { value: "eta", label: "Fastest" },
];

export function mealName(date) {
  const h = date.getHours();
  if (h < 11) return "breakfast";
  if (h < 16) return "lunch";
  if (h < 19) return "a snack";
  return "dinner";
}
