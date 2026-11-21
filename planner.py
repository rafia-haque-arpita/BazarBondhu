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
