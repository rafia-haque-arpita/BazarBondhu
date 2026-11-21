# Nutrition and calorie analysis module
# Calorie and dietary nutrition calculation module# Nutrition values are PER 100 g of the edible food (approximate, typical food-table values).
# Replace them with the Bangladesh Food Composition Table before you submit.
# g    = grams in one purchase unit (1 kg = 1000 g, 1 litre of oil about 920 g, 1 egg about 50 g)
# yld  = edible share after peel, bone and shell
# min / max = weekly limits per adult-equivalent, in the purchase unit
_RAW = {
    "Rice (coarse)":            dict(label="Rice",            bn="চাল",          emoji="🍚", group="staple",  unit="kg",    g=1000, yld=1.00, kcal=360, protein=7.0,  carbs=79.0, fat=0.6,   fibre=1.3, min=0.0, max=2.5,  rich="Quick energy (carbohydrate)"),
    "Wheat flour":              dict(label="Wheat flour",     bn="আটা",          emoji="🌾", group="staple",  unit="kg",    g=1000, yld=1.00, kcal=340, protein=12.0, carbs=72.0, fat=1.7,   fibre=2.7, min=0.0, max=0.7,  rich="Energy, B vitamins, some fibre"),
    "Potatoes (Holland, white)":dict(label="Potato",          bn="আলু",          emoji="🥔", group="staple",  unit="kg",    g=1000, yld=0.85, kcal=77,  protein=2.0,  carbs=17.0, fat=0.1,   fibre=2.2, min=0.0, max=1.0,  rich="Energy, potassium, vitamin C"),
    "Lentils (masur)":          dict(label="Lentils (masur)", bn="মসুর ডাল",     emoji="🫘", group="protein", unit="kg",    g=1000, yld=1.00, kcal=350, protein=25.0, carbs=60.0, fat=1.1,   fibre=11.0,min=0.2, max=0.7,  rich="Plant protein, iron, folate, fibre"),
    "Eggs (brown)":             dict(label="Eggs",            bn="ডিম",          emoji="🥚", group="protein", unit="piece", g=50,   yld=0.88, kcal=143, protein=12.6, carbs=0.7,  fat=9.5,   fibre=0.0, min=0.0, max=7,    rich="Complete protein, vitamins B12, A and D"),
    "Meat (chicken, broiler)":  dict(label="Chicken",         bn="মুরগি",        emoji="🍗", group="protein", unit="kg",    g=1000, yld=0.65, kcal=120, protein=21.0, carbs=0.0,  fat=3.5,   fibre=0.0, min=0.0, max=0.7,  rich="Lean protein, niacin (B3)"),
    "Fish (live, pangasius)":   dict(label="Fish",            bn="পাঙ্গাস মাছ", emoji="🐟", group="protein", unit="kg",    g=1000, yld=0.60, kcal=90,  protein=15.0, carbs=0.0,  fat=3.0,   fibre=0.0, min=0.2, max=0.7,  rich="Protein, vitamin B12"),
    "Oil (soybean, fortified)": dict(label="Soybean oil",     bn="সয়াবিন তেল", emoji="🛢️", group="oil",     unit="L",     g=920,  yld=1.00, kcal=884, protein=0.0,  carbs=0.0,  fat=100.0, fibre=0.0, min=0.1, max=0.25, rich="Concentrated energy, vitamin E, essential fats"),
    "Sugar":                    dict(label="Sugar",           bn="চিনি",         emoji="🍬", group="other",   unit="kg",    g=1000, yld=1.00, kcal=387, protein=0.0,  carbs=100.0,fat=0.0,   fibre=0.0, min=0.0, max=0.25, rich="Quick energy only, no other nutrients"),
    "Onions (imported, China)": dict(label="Onion",           bn="পেঁয়াজ",      emoji="🧅", group="spice",   unit="kg",    g=1000, yld=0.90, kcal=40,  protein=1.1,  carbs=9.3,  fat=0.1,   fibre=1.7, min=0.2, max=0.8,  rich="Flavour, a little vitamin C"),
    "Garlic (imported, China)": dict(label="Garlic",          bn="রসুন",         emoji="🧄", group="spice",   unit="kg",    g=1000, yld=0.85, kcal=149, protein=6.4,  carbs=33.0, fat=0.5,   fibre=2.1, min=0.0, max=0.1,  rich="Flavour, small amounts of vitamins B6 and C"),
    "Chili (green)":            dict(label="Green chili",     bn="কাঁচা মরিচ",   emoji="🌶️", group="spice",   unit="kg",    g=1000, yld=0.90, kcal=40,  protein=2.0,  carbs=9.0,  fat=0.2,   fibre=1.5, min=0.0, max=0.1,  rich="Vitamin C, flavour"),
    "Spinach (red)":            dict(label="Red spinach",     bn="লাল শাক",      emoji="🥬", group="veg",     unit="kg",    g=1000, yld=0.80, kcal=23,  protein=2.9,  carbs=3.6,  fat=0.4,   fibre=2.2, min=0.0, max=1.5,  rich="Iron, vitamin A, vitamin C, folate"),
    "Spinach (malabar)":        dict(label="Malabar spinach", bn="পুঁই শাক",     emoji="🌿", group="veg",     unit="kg",    g=1000, yld=0.80, kcal=19,  protein=1.8,  carbs=3.4,  fat=0.3,   fibre=2.0, min=0.0, max=1.5,  rich="Vitamin A, vitamin C, calcium, iron"),
    "Papaya (green)":           dict(label="Green papaya",    bn="কাঁচা পেঁপে",  emoji="🍈", group="veg",     unit="kg",    g=1000, yld=0.70, kcal=43,  protein=0.5,  carbs=11.0, fat=0.3,   fibre=1.7, min=0.0, max=1.5,  rich="Vitamin C, fibre"),
    "Gourd (bottle)":           dict(label="Bottle gourd",    bn="লাউ",          emoji="🥒", group="veg",     unit="kg",    g=1000, yld=0.85, kcal=14,  protein=0.6,  carbs=3.4,  fat=0.0,   fibre=0.5, min=0.0, max=1.5,  rich="Water-rich, light on the stomach, some fibre"),
    "Snake gourd":              dict(label="Snake gourd",     bn="চিচিঙ্গা",     emoji="🌱", group="veg",     unit="kg",    g=1000, yld=0.90, kcal=18,  protein=0.6,  carbs=3.9,  fat=0.3,   fibre=0.9, min=0.0, max=1.5,  rich="Water-rich, some fibre"),
    # ── 15 additional foods from the price CSV ────────────────────────
    "Oil (palm)":               dict(label="Palm oil",        bn="পাম তেল",       emoji="🛢️", group="oil",     unit="L",     g=920,  yld=1.00, kcal=884, protein=0.0,  carbs=0.0,  fat=100.0, fibre=0.0, min=0.0, max=0.20, rich="Concentrated energy, some vitamin E"),
    "Bananas (ripe)":           dict(label="Banana",          bn="পাকা কলা",      emoji="🍌", group="veg",     unit="piece", g=120,  yld=0.65, kcal=89,  protein=1.1,  carbs=23.0, fat=0.3,   fibre=2.6, min=0.0, max=7,    rich="Potassium, quick energy, vitamin B6"),
    "Tomatoes (red)":           dict(label="Tomato",          bn="টমেটো",         emoji="🍅", group="veg",     unit="kg",    g=1000, yld=0.95, kcal=18,  protein=0.9,  carbs=3.9,  fat=0.2,   fibre=1.2, min=0.0, max=1.0,  rich="Vitamin C, lycopene, vitamin A"),
    "Eggplants":                dict(label="Eggplant",        bn="বেগুন",         emoji="🍆", group="veg",     unit="kg",    g=1000, yld=0.90, kcal=25,  protein=1.0,  carbs=6.0,  fat=0.2,   fibre=3.0, min=0.0, max=1.5,  rich="Fibre, antioxidants"),
    "Pumpkin":                  dict(label="Pumpkin",         bn="মিষ্টি কুমড়া",  emoji="🎃", group="veg",     unit="kg",    g=1000, yld=0.75, kcal=26,  protein=1.0,  carbs=6.5,  fat=0.1,   fibre=0.5, min=0.0, max=1.5,  rich="Vitamin A (beta-carotene), fibre"),
    "Meat (beef)":              dict(label="Beef",            bn="গরুর মাংস",     emoji="🥩", group="protein", unit="kg",    g=1000, yld=0.70, kcal=250, protein=26.0, carbs=0.0,  fat=15.0,  fibre=0.0, min=0.0, max=0.5,  rich="Complete protein, iron, zinc, vitamin B12"),
    "Cabbage":                  dict(label="Cabbage",         bn="বাঁধাকপি",      emoji="🥬", group="veg",     unit="kg",    g=1000, yld=0.85, kcal=25,  protein=1.3,  carbs=5.8,  fat=0.1,   fibre=2.5, min=0.0, max=1.5,  rich="Vitamin C, vitamin K, fibre"),
    "Cauliflower":              dict(label="Cauliflower",     bn="ফুলকপি",        emoji="🥦", group="veg",     unit="kg",    g=1000, yld=0.60, kcal=25,  protein=1.9,  carbs=5.0,  fat=0.3,   fibre=2.0, min=0.0, max=1.5,  rich="Vitamin C, vitamin K, folate"),
    "Carrots":                  dict(label="Carrot",          bn="গাজর",          emoji="🥕", group="veg",     unit="kg",    g=1000, yld=0.90, kcal=41,  protein=0.9,  carbs=10.0, fat=0.2,   fibre=2.8, min=0.0, max=1.0,  rich="Vitamin A (beta-carotene), fibre"),
    "Cucumber (short, khira)":  dict(label="Cucumber",        bn="শসা",           emoji="🥒", group="veg",     unit="kg",    g=1000, yld=0.90, kcal=15,  protein=0.7,  carbs=3.6,  fat=0.1,   fibre=0.5, min=0.0, max=1.0,  rich="Water-rich, refreshing, vitamin K"),
    "Gourd (bitter)":           dict(label="Bitter gourd",    bn="করলা",          emoji="🌿", group="veg",     unit="kg",    g=1000, yld=0.85, kcal=17,  protein=1.0,  carbs=3.7,  fat=0.2,   fibre=2.8, min=0.0, max=1.0,  rich="May help blood sugar, vitamin C, fibre"),
    "Ginger (imported)":        dict(label="Ginger",          bn="আদা",           emoji="🫚", group="spice",   unit="kg",    g=1000, yld=0.85, kcal=80,  protein=1.8,  carbs=18.0, fat=0.8,   fibre=2.0, min=0.0, max=0.1,  rich="Flavour, may help digestion"),
    "Lemon (medium size)":      dict(label="Lemon",           bn="লেবু",          emoji="🍋", group="veg",     unit="piece", g=60,   yld=0.60, kcal=29,  protein=1.1,  carbs=9.3,  fat=0.3,   fibre=2.8, min=0.0, max=7,    rich="Vitamin C, flavour"),
    "Salt (iodized, Molla)":    dict(label="Salt",            bn="লবণ",           emoji="🧂", group="other",   unit="kg",    g=1000, yld=1.00, kcal=0,   protein=0.0,  carbs=0.0,  fat=0.0,   fibre=0.0, min=0.05,max=0.15, rich="Iodine (if iodized), essential mineral"),
    "Turmeric (powder, Fresh)": dict(label="Turmeric",        bn="হলুদ",          emoji="🟡", group="spice",   unit="kg",    g=1000, yld=1.00, kcal=354, protein=7.8,  carbs=65.0, fat=10.0,  fibre=21.0,min=0.0, max=0.05, rich="Curcumin (anti-inflammatory), colour"),
}
NUTRIENTS = ("kcal", "protein", "carbs", "fat", "fibre")

FOODS = {}
for _k, _v in _RAW.items():
    f = dict(_v)
    f["per100"] = {n: _v[n] for n in NUTRIENTS}
    factor = _v["g"] * _v["yld"] / 100            # edible 100 g portions in one purchase unit
    for n in NUTRIENTS:
        f[n] = _v[n] * factor                     # nutrition per purchase unit
    FOODS[_k] = f

# Daily needs per adult-equivalent (simple approximation; a child counts as 0.7).
KCAL_PER_DAY = 2100
PROTEIN_PER_DAY = 50
VEG_MIN_PER_WEEK = 1.4      # kg of vegetables per adult-equivalent per week
CHILD_WEIGHT = 0.7

LOCAL_UNITS = {
    "kg": ("kg", 1.0), "gram": ("kg", 0.001), "pao": ("kg", 0.2333), "ser": ("kg", 0.9331),
    "maund": ("kg", 37.32), "piece": ("piece", 1), "hali": ("piece", 4), "dozen": ("piece", 12),
}

# Emoji for every product in the CSV (first keyword that matches wins).
_EMOJI = [("rice", "🍚"), ("wheat", "🌾"), ("potato", "🥔"), ("egg", "🥚"), ("fish", "🐟"), ("chicken", "🍗"),
          ("beef", "🥩"), ("meat", "🥩"), ("milk", "🥛"), ("sugar", "🍬"), ("salt", "🧂"), ("turmeric", "🟡"),
          ("oil", "🛢️"), ("lentil", "🫘"), ("chickpea", "🫘"), ("bean", "🫘"), ("hyacinth", "🫘"),
          ("apple", "🍎"), ("banana", "🍌"), ("orange", "🍊"), ("lemon", "🍋"), ("tomato", "🍅"),
          ("carrot", "🥕"), ("cabbage", "🥬"), ("cauliflower", "🥦"), ("eggplant", "🍆"), ("cucumber", "🥒"),
          ("gourd", "🥒"), ("pumpkin", "🎃"), ("papaya", "🍈"), ("spinach", "🥬"), ("onion", "🧅"),
          ("garlic", "🧄"), ("chili", "🌶️"), ("ginger", "🌿")]


def emoji_for(product):
    p = product.lower()
    for key, e in _EMOJI:
        if key in p:
            return e
    return "🛒"

# Banglish / Bangla spellings people type when searching (key = word found in the product name).
ALIASES = {
    "rice": "chal chaul chaal bhat চাল ভাত", "wheat": "atta ata flour moida আটা ময়দা", "potato": "alu aloo আলু",
    "lentil": "dal daal masur mosur mushur dal মসুর ডাল", "chickpea": "chola boot ছোলা", "mung": "moog mug dal মুগ",
    "egg": "dim dimm ডিম", "chicken": "murgi murgir mangsho broiler মুরগি", "beef": "goru gorur mangsho গরু",
    "fish": "mach maach pangas pangash tilapia মাছ", "oil": "tel taal soyabean tel shorishar tel তেল", "sugar": "chini cini চিনি",
    "salt": "lobon nun লবণ", "onion": "peyaj piyaj pyaj peaj পেঁয়াজ", "garlic": "roshun rasun রসুন", "ginger": "ada আদা",
    "chili": "morich lonka kacha morich মরিচ", "turmeric": "holud halud হলুদ", "tomato": "tomato tometo টমেটো",
    "cabbage": "badhakopi bandhakopi বাঁধাকপি", "cauliflower": "phulkopi fulkopi ফুলকপি", "carrot": "gajor গাজর",
    "eggplant": "begun brinjal বেগুন", "cucumber": "shosha khira শসা", "pumpkin": "mishti kumra kumro কুমড়া",
    "bottle": "lau lao laau লাউ", "bitter": "korola karola করলা", "snake": "chichinga chinga চিচিঙ্গা",
    "papaya": "pepe pepay পেঁপে", "spinach": "shak shaak palong pui lal shak শাক", "banana": "kola kolla কলা",
    "apple": "apel আপেল", "orange": "komola malta কমলা", "lemon": "lebu লেবু", "milk": "dudh dud দুধ",
}
