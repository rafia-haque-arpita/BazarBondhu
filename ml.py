# Baseline regression training pipeline for price prediction
# Price estimation and fair-price checker helper functions
"""AI / ML features. Everything here learns from the price CSV."""
from functools import lru_cache
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import silhouette_score
from sklearn.model_selection import KFold, cross_val_predict
from data import load_prices
from nutrition import FOODS, ALIASES


# ============================================================
# 1. Price estimation (gradient boosting) + fair-price checker
# ============================================================
@lru_cache(maxsize=1)
def _prepared():
    df = load_prices().reset_index(drop=True)
    df["lp"] = np.log(df["price_bdt"])
    df["month"] = (df["price_date"].dt.year - 2025) * 12 + df["price_date"].dt.month - 10
    med = df.groupby("product")["lp"].median()
    df["rel"] = df["lp"] - df["product"].map(med)
    return df


def _features(df, product, district, division, month, skip=None):
    pm = df[(df["product"] == product) & (df.index != skip)]
    if len(pm) < 3:
        return None
    nat = pm["lp"].median()
    dv = pm.loc[pm["division"] == division, "lp"]
    divm = dv.median() if len(dv) else nat
    dr = df[(df["district"] == district) & (df.index != skip) & (df["product"] != product)]
    lvl = dr["rel"].mean() if len(dr) else 0.0
    return [nat, divm - nat, lvl, len(dr), month, len(pm)]


@lru_cache(maxsize=1)
def price_model():
    df = _prepared()
    X, y, base = [], [], []
    for i, r in df.iterrows():
        f = _features(df, r["product"], r["district"], r["division"], r["month"], skip=i)
        if f:
            X.append(f); y.append(r["lp"]); base.append(f[0] + f[1])    # baseline = division median
    X, y, base = np.array(X), np.array(y), np.array(base)
    gbr = GradientBoostingRegressor(n_estimators=150, max_depth=2, learning_rate=0.05, random_state=0)
    cv = cross_val_predict(gbr, X, y, cv=KFold(5, shuffle=True, random_state=0))
    err = lambda p: float(np.mean(np.abs(np.exp(p) - np.exp(y)) / np.exp(y)) * 100)
    metrics = dict(n=len(y), model_mape=err(cv), baseline_mape=err(base), sigma=float(np.std(cv - y)))
    gbr.fit(X, y)
    ref_month = int(df["month"].mode().iloc[0])
    return gbr, metrics, ref_month


def expected_price(product, district):
    """Model estimate of the fair price (per unit) in this district, ignoring the district's own record."""
    df = _prepared()
    gbr, m, ref = price_model()
    division = df.loc[df["district"] == district, "division"].iloc[0]
    skip = df.index[(df["product"] == product) & (df["district"] == district)]
    f = _features(df, product, district, division, ref, skip=skip[0] if len(skip) else None)
    if f is None:
        return None
    mid = float(np.exp(gbr.predict([f])[0]))
    s = m["sigma"]
    return dict(mid=mid, low=mid * np.exp(-1.28 * s), high=mid * np.exp(1.28 * s), sigma=s)


@lru_cache(maxsize=1)
def estimates():
    """AI price estimates for every (district, food) pair with no local record."""
    df = _prepared()
    have = set(zip(df["district"], df["product"]))
    out = {}
    for d in df["district"].unique():
        for p in FOODS:
            if (d, p) not in have:
                e = expected_price(p, d)
                if e:
                    out[(d, p)] = e["mid"]
    return out


def verdict(quoted, e):
    z = np.log(quoted / e["mid"]) / e["sigma"]
    if z < -1: return "good", "Good deal", z
    if z <= 1: return "fair", "Fair price", z
    if z <= 2: return "high", "A bit high", z
    return "very", "Very high", z


# ============================================================
# 2. Banglish-friendly search (TF-IDF on character n-grams)
# ============================================================
@lru_cache(maxsize=1)
def _search_index():
    prods = sorted(_prepared()["product"].unique())
    docs = []
    for p in prods:
        extra = " ".join(a for k, a in ALIASES.items() if k in p.lower())
        docs.append(f"{p} {FOODS[p]['label']} {FOODS[p]['bn']} {extra}".lower() if p in FOODS else f"{p} {extra}".lower())
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4)).fit(docs)
    return prods, vec, vec.transform(docs)


def smart_search(query, threshold=0.2):
    """Return {product: score}. Understands 'peyaj', 'piyaj', 'dal', 'murgi', Bangla script…"""
    prods, vec, mat = _search_index()
    q = vec.transform([query.lower().strip()])
    sims = (mat @ q.T).toarray().ravel()
    return {p: float(s) for p, s in zip(prods, sims) if s >= threshold}


# ============================================================
# 3. Market zones (k-means on district price patterns)
# ============================================================
@lru_cache(maxsize=1)
def market_zones():
    df = _prepared()
    top = df["product"].value_counts().head(12).index
    piv = df[df["product"].isin(top)].pivot(index="district", columns="product", values="rel")
    level = df.groupby("district")["rel"].mean()
    piv = piv.apply(lambda col: col.fillna(level.reindex(piv.index)))      # missing -> district's own level
    km = KMeans(n_clusters=3, n_init=10, random_state=0).fit(piv.values)
    order = pd.Series(level.reindex(piv.index).values).groupby(km.labels_).mean().sort_values().index.tolist()
    names = {order[0]: "Lower-price zone", order[1]: "Mid-price zone", order[2]: "Higher-price zone"}
    out = pd.DataFrame({"district": piv.index, "zone": [names[l] for l in km.labels_],
                        "price_index": ((np.exp(level.reindex(piv.index).values) - 1) * 100).round(1)})
    out["division"] = out["district"].map(df.drop_duplicates("district").set_index("district")["division"])
    return out.sort_values("price_index"), float(silhouette_score(piv.values, km.labels_))
# End of ML forecasting module