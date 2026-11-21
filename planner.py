import pandas as pd
from scipy.optimize import linprog
from data import get_price
from nutrition import (FOODS, KCAL_PER_DAY, PROTEIN_PER_DAY, VEG_MIN_PER_WEEK, CHILD_WEIGHT)

COLS = ["kcal", "protein", "carbs", "fat", "fibre"]


def _setup(df, district, adults, children, excluded, price_change, days):
    aeq = adults + children * CHILD_WEIGHT                      # adult-equivalents
    items = list(FOODS)
    info = {p: get_price(df, p, district) for p in items}
    price = [info[p][0] * (price_change or {}).get(p, 1.0) for p in items]
    scale = days / 7
    bounds = [(0, 0) if p in excluded else (FOODS[p]["min"] * aeq * scale, FOODS[p]["max"] * aeq * scale) for p in items]
    return aeq, items, info, price, bounds


def _make_plan(items, info, price, x, aeq, days, budget, shadow=None):
    rows = []
    for p, q, pr in zip(items, x, price):
        if q > 1e-6:
            f = FOODS[p]
            row = dict(product=p, item=f["label"], qty=round(float(q), 3), unit=f["unit"], price=round(pr, 1),
                       cost=round(float(q * pr), 1), price_date=info[p][1], price_source=info[p][2])
            row.update({n: float(q * f[n]) for n in COLS})
            rows.append(row)
    plan = pd.DataFrame(rows)
    total = float(plan["cost"].sum())
    need_k, need_p = KCAL_PER_DAY * days * aeq, PROTEIN_PER_DAY * days * aeq
    summary = dict(total=round(total, 1), within_budget=bool(total <= budget + 0.5), left=round(budget - total, 1),
                   energy_pct=round(100 * plan["kcal"].sum() / need_k), protein_pct=round(100 * plan["protein"].sum() / need_p),
                   need_kcal=need_k, need_protein=need_p, shadow=shadow, **{"tot_" + n: float(plan[n].sum()) for n in COLS})
    return plan, summary


def build_plan(df, district, adults, children, budget, excluded=(), price_change=None, days=7):
    """Cheapest list that meets energy, protein and vegetable needs for `days` days."""
    aeq, items, info, price, bounds = _setup(df, district, adults, children, excluded, price_change, days)
    kcal = [FOODS[p]["kcal"] for p in items]
    prot = [FOODS[p]["protein"] for p in items]
    veg = [1 if FOODS[p]["group"] == "veg" else 0 for p in items]
    A = [[-k for k in kcal], [-g for g in prot], [-v for v in veg]]
    b = [-KCAL_PER_DAY * days * aeq, -PROTEIN_PER_DAY * days * aeq, -VEG_MIN_PER_WEEK * aeq * days / 7]
    res = linprog(price, A_ub=A, b_ub=b, bounds=bounds, method="highs")
    if not res.success:
        return None, None
    m = res.ineqlin.marginals          # shadow prices: how much the cost rises per extra unit of each need
    shadow = dict(kcal100=max(0.0, -float(m[0]) * 100), protein10=max(0.0, -float(m[1]) * 10))
return _make_plan(items, info, price, res.x, aeq, days, budget, shadow)


def best_for_budget(df, district, adults, children, budget, excluded=(), days=7):
    """When the budget is too small: the list that gets as close as possible to the nutrition targets."""
    aeq, items, info, price, bounds = _setup(df, district, adults, children, excluded, None, days)
    n = len(items)
    need_k, need_p = KCAL_PER_DAY * days * aeq, PROTEIN_PER_DAY * days * aeq
    A = [[-FOODS[p]["kcal"] for p in items] + [need_k],
         [-FOODS[p]["protein"] for p in items] + [need_p],
         price + [0]]
    b = [0, 0, budget]
    bnds = [(0, hi) for (_, hi) in bounds] + [(0, 1)]            # drop variety minimums
    res = linprog([0] * n + [-1], A_ub=A, b_ub=b, bounds=bnds, method="highs")
    if not res.success:
        return None, None
    return _make_plan(items, info, price, res.x[:n], aeq, days, budget)


def mile_kini(single_total, families, discount_pct):
    retail = single_total * families
    bulk = retail * (1 - discount_pct / 100)
    return dict(retail=round(retail), bulk=round(bulk), saving_per_family=round((retail - bulk) / families))


_BASIS = {"staple": ("kcal", "same energy"), "protein": ("protein", "same protein"), "veg": (None, "same weight")}


def swap_ideas(df, plan, district, excluded=()):
    best = {}
    for _, r in plan.iterrows():
        g = FOODS[r["product"]]["group"]
        if g not in _BASIS:
            continue
        metric, basis = _BASIS[g]
        amt = lambda p, q: q if metric is None else q * FOODS[p][metric]
        have = amt(r["product"], r["qty"])
        if have <= 0:
            continue
        for p, f in FOODS.items():
            if p == r["product"] or f["group"] != g or p in excluded or amt(p, 1) <= 0:
                continue
            q2 = have / amt(p, 1)
            cost2 = q2 * get_price(df, p, district)[0]
            saving = r["cost"] - cost2
            if saving > 0.05 * r["cost"] and saving > best.get(r["item"], {}).get("saving", 0):
                best[r["item"]] = dict(from_item=r["item"], from_emoji=FOODS[r["product"]]["emoji"], to_item=f["label"],
                                       to_emoji=f["emoji"], qty=round(q2, 2), unit=f["unit"], old_cost=round(float(r["cost"])),
                                       new_cost=round(float(cost2)), saving=round(float(saving)), basis=basis)
    return sorted(best.values(), key=lambda d: -d["saving"])


def district_costs(df, adults, children, excluded=(), days=7):
    rows = []
    for (d, div) in df[["district", "division"]].drop_duplicates().itertuples(index=False):
        plan, s = build_plan(df, d, adults, children, 1e9, excluded, None, days)
        if plan is not None:
            rows.append(dict(district=d, division=div, cost=s["total"]))
    return pd.DataFrame(rows).sort_values("cost").reset_index(drop=True)