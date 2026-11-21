"""Meal recommendation and AI diet planning for BazarBondhu.

1. Content-based Meal Recommender  (cosine similarity on nutrition profiles)
2. RL-inspired Varied Diet Planner (REINFORCE-like Monte Carlo policy search)
"""
import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

from data import get_price
from nutrition import FOODS, KCAL_PER_DAY, PROTEIN_PER_DAY, CHILD_WEIGHT


# ============================================================
# 1. CONTENT-BASED MEAL RECOMMENDER
# ============================================================

def _profile(product):
    """Normalized nutrition vector for a product (per 100 g)."""
    p = FOODS[product]["per100"]
    return np.array([p["kcal"] / 400, p["protein"] / 25, p["carbs"] / 100,
                     p["fat"] / 100, p["fibre"] / 12])


def find_alternatives(excluded, district, df, top_n=3):
    """For each excluded food, find the top-N nutritionally similar alternatives.

    Returns a list of dicts, one per excluded food, each with an 'alternatives' list.
    """
    available = [p for p in FOODS if p not in excluded]
    if not available:
        return []
    avail_profiles = np.array([_profile(p) for p in available])
    results = []
    for ex in excluded:
        if ex not in FOODS:
            continue
        ex_profile = _profile(ex).reshape(1, -1)
        sims = cosine_similarity(ex_profile, avail_profiles)[0]
        ex_price = get_price(df, ex, district)[0]
        indices = np.argsort(-sims)[:top_n]
        alts = []
        for i in indices:
            alt = available[i]
            alt_price = get_price(df, alt, district)[0]
            f = FOODS[alt]
            alts.append(dict(
                product=alt, label=f["label"], emoji=f["emoji"], group=f["group"],
                similarity=round(float(sims[i]) * 100),
                price=alt_price, unit=f["unit"],
                savings_pct=round((ex_price - alt_price) / ex_price * 100) if ex_price else 0,
                rich=f["rich"],
            ))
        results.append(dict(
            excluded=ex,
            excluded_label=FOODS[ex]["label"],
            excluded_emoji=FOODS[ex]["emoji"],
            alternatives=alts,
        ))
    return results


# ============================================================
# 2. RL-INSPIRED VARIED DIET PLANNER  (REINFORCE-like)
# ============================================================

def _reward(q, items, prices, aeq, days, budget):
    """Reward = weighted combination of nutrition, variety, group diversity, budget."""
    n = len(items)
    total_cost = sum(q[i] * prices[i] for i in range(n))
    total_kcal = sum(q[i] * FOODS[items[i]]["kcal"] for i in range(n))
    total_prot = sum(q[i] * FOODS[items[i]]["protein"] for i in range(n))
    need_k = KCAL_PER_DAY * days * aeq
    need_p = PROTEIN_PER_DAY * days * aeq

    # Nutrition coverage  (0–1, capped at 1.2 then normalised)
    energy_r = min(total_kcal / need_k, 1.2) / 1.2
    protein_r = min(total_prot / need_p, 1.2) / 1.2
    nutrition = (energy_r + protein_r) / 2

    # Variety: fraction of foods used
    used = sum(1 for x in q if x > 0.01)
    variety = used / n

    # Group diversity: how many food groups are represented
    all_groups = set(FOODS[p]["group"] for p in items)
    used_groups = set(FOODS[items[i]]["group"] for i in range(n) if q[i] > 0.01)
    group_div = len(used_groups) / max(len(all_groups), 1)

    # Budget compliance
    if total_cost <= budget:
        budget_r = 1.0
    elif total_cost <= budget * 1.1:
        budget_r = 0.5
    else:
        budget_r = max(0.0, 1.0 - (total_cost - budget) / budget)

    return 0.35 * nutrition + 0.25 * variety + 0.15 * group_div + 0.25 * budget_r


def varied_diet_plan(df, district, adults, children, budget, excluded=(), days=7,
                     episodes=300):
    """RL-inspired diet planner using REINFORCE-like Monte Carlo policy search.

    Training loop (runs in-browser, ~0.5 s):
      1. Maintain a Gaussian policy μ, σ over food quantities.
      2. Each episode: sample quantities → clip to bounds → compute reward.
      3. Update μ toward higher-reward samples (REINFORCE with running-mean baseline).
      4. Return the best plan found across all episodes.
    """
    aeq = adults + children * CHILD_WEIGHT
    items = [p for p in FOODS if p not in excluded]
    n = len(items)
    if n == 0:
        return None, None, []

    prices = [get_price(df, p, district)[0] for p in items]
    lo = np.array([FOODS[p]["min"] * aeq * days / 7 for p in items])
    hi = np.array([FOODS[p]["max"] * aeq * days / 7 for p in items])

    # Initialise policy near midpoint of allowed range
    mu = (lo + hi) / 2
    sigma = np.maximum((hi - lo) / 4, 0.01)

    best_q = mu.copy()
    best_r = -1e9
    history = []
    lr = 0.03

    for _ in range(episodes):
        noise = np.random.randn(n) * sigma
        q = np.clip(mu + noise, lo, hi)
        # soft budget enforcement
        cost = sum(q[i] * prices[i] for i in range(n))
        if cost > budget * 1.05:
            q *= budget / cost
            q = np.clip(q, lo, hi)
        r = _reward(q, items, prices, aeq, days, budget)
        history.append(float(r))
        if r > best_r:
            best_r = r
            best_q = q.copy()
        # REINFORCE update
        baseline = sum(history) / len(history)
        mu += lr * (r - baseline) * noise / (sigma + 1e-8)
        mu = np.clip(mu, lo, hi)

    # Build output DataFrame (same schema as build_plan)
    rows = []
    for i in range(n):
        if best_q[i] < 0.01:
            continue
        p = items[i]
        f = FOODS[p]
        pr, dt, src = get_price(df, p, district)
        qty = round(float(best_q[i]), 3)
        row = dict(product=p, item=f["label"], qty=qty, unit=f["unit"],
                   price=round(pr, 1), cost=round(qty * pr, 1),
                   price_date=dt, price_source=src)
        row.update({nt: float(qty * f[nt]) for nt in ("kcal", "protein", "carbs", "fat", "fibre")})
        rows.append(row)

    plan = pd.DataFrame(rows)
    total = float(plan["cost"].sum())
    need_k = KCAL_PER_DAY * days * aeq
    need_p = PROTEIN_PER_DAY * days * aeq
    summary = dict(
        total=round(total, 1), left=round(budget - total, 1),
        energy_pct=round(100 * plan["kcal"].sum() / need_k),
        protein_pct=round(100 * plan["protein"].sum() / need_p),
        variety_count=len(plan), total_foods=n,
        variety_pct=round(100 * len(plan) / n),
        best_reward=round(best_r, 3), episodes=episodes,
        tot_kcal=float(plan["kcal"].sum()), tot_protein=float(plan["protein"].sum()),
    )
    return plan, summary, history


# ============================================================
# 3. DAY-BY-DAY BREAKDOWN
# ============================================================

_DAYS = ["Saturday", "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]


def split_into_days(plan, days=7):
    """Split a weekly RL plan into day-by-day meal suggestions.

    Strategy: rotate foods across days ensuring each day has items from
    multiple food groups.  Uses round-robin assignment with group-aware
    balancing so that different days emphasise different foods.
    """
    if plan is None or plan.empty or days < 1:
        return []

    # Categorise plan items by food group
    groups: dict[str, list] = {}
    for _, row in plan.iterrows():
        g = FOODS.get(row["product"], {}).get("group", "other")
        groups.setdefault(g, []).append(row)

    daily_plans = []
    for d in range(days):
        day_items = []
        for group_name in ["staple", "protein", "veg", "oil", "spice", "other"]:
            items = groups.get(group_name, [])
            if not items:
                continue
            for idx, item in enumerate(items):
                base_share = 1.0 / days
                # Emphasise a different item each day for variety
                if (d + idx) % max(len(items), 1) == 0:
                    share = min(base_share * 1.4, 1.0)
                else:
                    share = base_share * (1.0 - 0.4 / max(len(items) - 1, 1))

                day_qty = round(float(item["qty"]) * share, 3)
                if day_qty < 0.001:
                    continue
                day_items.append(dict(
                    product=item["product"], item=item["item"],
                    qty=day_qty, unit=item["unit"],
                    price=item["price"],
                    cost=round(day_qty * item["price"], 1),
                    group=FOODS.get(item["product"], {}).get("group", "other"),
                ))
        daily_plans.append(dict(
            day=d + 1,
            day_name=_DAYS[d % 7],
            items=day_items,
            total_cost=round(sum(x["cost"] for x in day_items), 1),
        ))
    return daily_plans


def split_into_days(plan, days=7):
    """Split a weekly RL plan into day-by-day meal suggestions.
    
    Strategy: rotate foods across days ensuring each day has:
    - At least 1 staple (rice/wheat/potato)
    - At least 1 protein source
    - At least 1 vegetable
    Uses round-robin assignment with group-aware balancing.
    """
    if plan is None or plan.empty or days < 1:
        return []
    
    from nutrition import FOODS
    
    # Categorise plan items by food group
    groups = {}
    for _, row in plan.iterrows():
        g = FOODS.get(row["product"], {}).get("group", "other")
        groups.setdefault(g, []).append(row)
    
    daily_plans = []
    for d in range(days):
        day_items = []
        for group_name in ["staple", "protein", "veg", "oil", "spice", "other"]:
            items = groups.get(group_name, [])
            if not items:
                continue
            # Round-robin: each day picks a different starting item
            for idx, item in enumerate(items):
                # Distribute qty across days - rotate emphasis
                # Primary day gets more, others get baseline
                base_share = 1.0 / days
                # Give slight variety: emphasise different items on different days
                if (d + idx) % max(len(items), 1) == 0:
                    share = min(base_share * 1.4, 1.0)
                else:
                    share = base_share * (1.0 - 0.4 / max(len(items) - 1, 1))
                
                day_qty = round(float(item["qty"]) * share, 3)
                if day_qty < 0.001:
                    continue
                day_items.append(dict(
                    product=item["product"],
                    item=item["item"],
                    qty=day_qty,
                    unit=item["unit"],
                    price=item["price"],
                    cost=round(day_qty * item["price"], 1),
                    group=FOODS.get(item["product"], {}).get("group", "other"),
                ))
        daily_plans.append(dict(
            day=d + 1,
            day_name=["Saturday", "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday"][d % 7],
            items=day_items,
            total_cost=round(sum(x["cost"] for x in day_items), 1),
        ))
    return daily_plans
summary = dict(
        total=round(total, 1), left=round(budget - total, 1),
        energy_pct=round(100 * plan["kcal"].sum() / need_k),
        protein_pct=round(100 * plan["protein"].sum() / need_p),
        variety_count=len(plan), total_foods=n,
        variety_pct=round(100 * len(plan) / n),
        best_reward=round(best_r, 3), episodes=episodes,
        tot_kcal=float(plan["kcal"].sum()), tot_protein=float(plan["protein"].sum()),
    )
    return plan, summary, history


# ============================================================
# 3. DAY-BY-DAY BREAKDOWN
# ============================================================

_DAYS = ["Saturday", "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]


def split_into_days(plan, days=7):
    """Split a weekly RL plan into day-by-day meal suggestions.

    Strategy: rotate foods across days ensuring each day has items from
    multiple food groups.  Uses round-robin assignment with group-aware
    balancing so that different days emphasise different foods.
    """
    if plan is None or plan.empty or days < 1:
        return []

    # Categorise plan items by food group
    groups: dict[str, list] = {}
    for _, row in plan.iterrows():
        g = FOODS.get(row["product"], {}).get("group", "other")
        groups.setdefault(g, []).append(row)

    daily_plans = []
    for d in range(days):
        day_items = []
        for group_name in ["staple", "protein", "veg", "oil", "spice", "other"]:
            items = groups.get(group_name, [])
            if not items:
                continue
            for idx, item in enumerate(items):
                base_share = 1.0 / days
                # Emphasise a different item each day for variety
                if (d + idx) % max(len(items), 1) == 0:
                    share = min(base_share * 1.4, 1.0)
                else:
                    share = base_share * (1.0 - 0.4 / max(len(items) - 1, 1))

                day_qty = round(float(item["qty"]) * share, 3)
                if day_qty < 0.001:
                    continue
                day_items.append(dict(
                    product=item["product"], item=item["item"],
                    qty=day_qty, unit=item["unit"],
                    price=item["price"],
                    cost=round(day_qty * item["price"], 1),
                    group=FOODS.get(item["product"], {}).get("group", "other"),
                ))
        daily_plans.append(dict(
            day=d + 1,
            day_name=_DAYS[d % 7],
            items=day_items,
            total_cost=round(sum(x["cost"] for x in day_items), 1),
        ))
    return daily_plans


def split_into_days(plan, days=7):
    """Split a weekly RL plan into day-by-day meal suggestions.
    
    Strategy: rotate foods across days ensuring each day has:
    - At least 1 staple (rice/wheat/potato)
    - At least 1 protein source
    - At least 1 vegetable
    Uses round-robin assignment with group-aware balancing.
    """
    if plan is None or plan.empty or days < 1:
        return []
    
    from nutrition import FOODS
    
    # Categorise plan items by food group
    groups = {}
    for _, row in plan.iterrows():
        g = FOODS.get(row["product"], {}).get("group", "other")
        groups.setdefault(g, []).append(row)
    
    daily_plans = []
    for d in range(days):
        day_items = []
        for group_name in ["staple", "protein", "veg", "oil", "spice", "other"]:
            items = groups.get(group_name, [])
            if not items:
                continue
            # Round-robin: each day picks a different starting item
            for idx, item in enumerate(items):
                # Distribute qty across days - rotate emphasis
                # Primary day gets more, others get baseline
                base_share = 1.0 / days
                # Give slight variety: emphasise different items on different days
                if (d + idx) % max(len(items), 1) == 0:
                    share = min(base_share * 1.4, 1.0)
                else:
                    share = base_share * (1.0 - 0.4 / max(len(items) - 1, 1))
                
                day_qty = round(float(item["qty"]) * share, 3)
                if day_qty < 0.001:
                    continue
                day_items.append(dict(
                    product=item["product"],
                    item=item["item"],
                    qty=day_qty,
                    unit=item["unit"],
                    price=item["price"],
                    cost=round(day_qty * item["price"], 1),
                    group=FOODS.get(item["product"], {}).get("group", "other"),
                ))
        daily_plans.append(dict(
            day=d + 1,
            day_name=["Saturday", "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday"][d % 7],
            items=day_items,
            total_cost=round(sum(x["cost"] for x in day_items), 1),
