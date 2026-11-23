"""Advanced AI / ML features for BazarBondhu.

Every function trains on the price CSV — no external APIs needed.
1. Price Anomaly Detection   (Isolation Forest)
2. Price Trend Forecasting   (Ridge regression + seasonality)
3. Neural Price Prediction   (MLPRegressor — a real neural network)
4. Smart Price Alerts        (robust Z-score change detection)
"""
from functools import lru_cache

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import Ridge
from sklearn.manifold import TSNE
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import LabelEncoder, StandardScaler

from data import load_prices
from nutrition import FOODS


# ============================================================
# 1. PRICE ANOMALY DETECTION  (Isolation Forest)
# ============================================================

@lru_cache(maxsize=1)
def detect_anomalies():
    """Train an Isolation Forest per product and return anomalous records."""
    df = load_prices()
    parts = []
    for product in df["product"].unique():
        sub = df[df["product"] == product].copy()
        if len(sub) < 4:
            continue
        sub["log_price"] = np.log(sub["price_bdt"])
        iso = IsolationForest(contamination=0.12, n_estimators=100, random_state=0)
        sub["anomaly"] = iso.fit_predict(sub[["log_price"]])
        sub["anomaly_score"] = iso.decision_function(sub[["log_price"]])
        outliers = sub[sub["anomaly"] == -1].copy()
        if outliers.empty:
            continue
        med = float(sub["price_bdt"].median())
        outliers["median_price"] = med
        outliers["pct_off"] = ((outliers["price_bdt"] - med) / med * 100).round(1)
        outliers["direction"] = outliers["pct_off"].apply(
            lambda x: "📈 Above median" if x > 0 else "📉 Below median")
        parts.append(outliers)
    return pd.concat(parts).sort_values("anomaly_score") if parts else pd.DataFrame()


def check_user_price(product, price):
    """Check whether a user-reported price is anomalous."""
    df = load_prices()
    sub = df[df["product"] == product]
    if len(sub) < 3:
        return dict(is_anomaly=False, z=0.0, message="Too few records to validate.")
    lp = np.log(sub["price_bdt"].values)
    z = float((np.log(price) - lp.mean()) / (lp.std() or 1.0))
    med = float(np.exp(lp.mean()))
    if abs(z) > 2.5:
        d = "higher" if z > 0 else "lower"
        return dict(is_anomaly=True, z=round(z, 2),
                    message=f"Unusual — {abs(z):.1f}σ {d} than typical (≈৳{med:,.0f}).", median=med)
    if abs(z) > 1.5:
        d = "high" if z > 0 else "low"
        return dict(is_anomaly=False, z=round(z, 2),
                    message=f"Slightly {d} but within range (≈৳{med:,.0f}).", median=med)
    return dict(is_anomaly=False, z=round(z, 2),
                message=f"Looks normal (≈৳{med:,.0f}).", median=med)


# ============================================================
# 2. PRICE TREND FORECASTING  (Ridge + seasonality)
# ============================================================

_MN = {1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun",
       7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec"}


@lru_cache(maxsize=1)
def price_forecasts():
    """Train a Ridge model per product to forecast next month's price."""
    df = load_prices().copy()
    df["mn"] = df["price_date"].dt.year * 12 + df["price_date"].dt.month
    df["sin"] = np.sin(2 * np.pi * df["price_date"].dt.month / 12)
    df["cos"] = np.cos(2 * np.pi * df["price_date"].dt.month / 12)
    df["lp"] = np.log(df["price_bdt"])
    out = {}
    for product in sorted(df["product"].unique()):
        s = df[df["product"] == product]
        if len(s) < 4:
            continue
        X, y = s[["mn", "sin", "cos"]].values, s["lp"].values
        m = Ridge(alpha=1.0).fit(X, y)
        last = int(s["mn"].max())
        nxt = last + 1
        nxt_cal = ((nxt - 1) % 12) + 1
        pred = float(np.exp(m.predict([[nxt, np.sin(2 * np.pi * nxt_cal / 12),
                                        np.cos(2 * np.pi * nxt_cal / 12)]])[0]))
        cur = float(s["price_bdt"].median())
        pct = round((pred - cur) / cur * 100, 1)
        monthly = s.groupby(s["price_date"].dt.month)["price_bdt"].median()
        cheap = int(monthly.idxmin()) if len(monthly) > 1 else None
        out[product] = dict(
            current=round(cur, 1), predicted=round(pred, 1), trend_pct=pct,
            direction="📈 Rising" if pct > 2 else ("📉 Falling" if pct < -2 else "➡️ Stable"),
            cheapest_month=_MN.get(cheap, "—"), n=len(s),
            label=FOODS[product]["label"] if product in FOODS else product,
        )
    return out


# ============================================================
# 3. NEURAL PRICE PREDICTION  (MLPRegressor)
# ============================================================

@lru_cache(maxsize=1)
def neural_price_model():
    """Train a 3-layer neural network on the full price data set.

    Uses one-hot encoding for product and division so the network can learn
    proper representations instead of treating label-encoded ints as ordinal.
    """
    df = load_prices().reset_index(drop=True).copy()
    df["lp"] = np.log(df["price_bdt"])
    df["month"] = (df["price_date"].dt.year - 2025) * 12 + df["price_date"].dt.month - 10
le_p = LabelEncoder().fit(df["product"])
    le_v = LabelEncoder().fit(df["division"])
    le_d = LabelEncoder().fit(df["district"])
    df["pid"] = le_p.transform(df["product"])
    df["vid"] = le_v.transform(df["division"])
    df["did"] = le_d.transform(df["district"])

    n_p, n_v = int(le_p.classes_.size), int(le_v.classes_.size)

    # One-hot product + one-hot division + district price-level + month
    # (district is too high-cardinality for one-hot; use its mean relative
    #  price level as a continuous feature instead)
    dist_level = df.groupby("district")["lp"].mean()
    df["dist_lvl"] = df["district"].map(dist_level)

    prod_oh = np.eye(n_p)[df["pid"].values]                        # (N, n_products)
    div_oh  = np.eye(n_v)[df["vid"].values]                        # (N, n_divisions)
    extra   = df[["dist_lvl", "month"]].values.astype(float)       # (N, 2)
    X = np.hstack([prod_oh, div_oh, extra])
    y = df["lp"].values

    sc = StandardScaler().fit(X)
    Xs = sc.transform(X)

    nn = MLPRegressor(hidden_layer_sizes=(64, 32, 8), activation="relu", solver="adam",
                      max_iter=800, random_state=0, early_stopping=True,
                      validation_fraction=0.15, alpha=0.001, learning_rate_init=0.003)
    cv = cross_val_predict(nn, Xs, y, cv=KFold(5, shuffle=True, random_state=0))
    mape = float(np.mean(np.abs(np.exp(cv) - np.exp(y)) / np.exp(y)) * 100)
    nn.fit(Xs, y)

    n_feat = X.shape[1]
    metrics = dict(mape=round(mape, 2), n=len(y),
                   n_products=n_p, n_districts=int(le_d.classes_.size),
                   n_divisions=n_v, n_features=n_feat,
                   arch="64 -> 32 -> 8",
                   loss_curve=list(nn.loss_curve_) if hasattr(nn, "loss_curve_") else [])
    return nn, sc, le_p, le_v, le_d, metrics


def _nn_features(product, district):
    """Build the one-hot feature vector for one (product, district) pair."""
    nn, sc, le_p, le_v, le_d, _ = neural_price_model()
    df = load_prices()
    row = df[df["district"] == district].iloc[0]
    month = (row["price_date"].year - 2025) * 12 + row["price_date"].month - 10
    try:
        pid = le_p.transform([product])[0]
        vid = le_v.transform([row["division"]])[0]
    except ValueError:
        return None
    n_p, n_v = int(le_p.classes_.size), int(le_v.classes_.size)
    prod_oh = np.zeros(n_p); prod_oh[pid] = 1
    div_oh  = np.zeros(n_v); div_oh[vid]  = 1
    dist_level = float(np.log(df.loc[df["district"] == district, "price_bdt"]).mean())
    X = np.concatenate([prod_oh, div_oh, [dist_level, month]]).reshape(1, -1)
    return sc.transform(X)


def neural_predict(product, district):
    """Predict a single price with the neural network."""
    nn, sc, le_p, le_v, le_d, _ = neural_price_model()
    Xs = _nn_features(product, district)
    if Xs is None:
        return None
    return round(float(np.exp(nn.predict(Xs)[0])), 1)


@lru_cache(maxsize=1)
def product_embeddings_2d():
    """Extract 2-D t-SNE embeddings of products from the neural network."""
    nn_model, sc, le_p, le_v, le_d, _ = neural_price_model()
    df = load_prices()
    products = sorted(le_p.classes_)
    embs = []
    for p in products:
        rows = df[df["product"] == p]
        Xlist = []
        for _, r in rows.iterrows():
            feat = _nn_features(p, r["district"])
            if feat is not None:
                Xlist.append(feat[0])
        if not Xlist:
            # Use first hidden layer size as fallback dim
            h_size = nn_model.coefs_[0].shape[1]
            embs.append(np.zeros(h_size))
            continue
        Xs = np.array(Xlist)
        h = np.maximum(0, Xs @ nn_model.coefs_[0] + nn_model.intercepts_[0])  # ReLU
        embs.append(h.mean(axis=0))
    embs = np.array(embs)
    perp = min(5, len(embs) - 1)
    if perp >= 1 and len(embs) >= 3:
        coords = TSNE(n_components=2, random_state=0, perplexity=perp).fit_transform(embs)
    else:
        coords = embs[:, :2] if embs.shape[1] >= 2 else np.zeros((len(embs), 2))
    labels = [FOODS[p]["label"] if p in FOODS else p for p in products]
    groups = [FOODS[p]["group"] if p in FOODS else "other" for p in products]
    return pd.DataFrame(dict(product=products, label=labels, group=groups,
                             x=coords[:, 0], y=coords[:, 1]))


# ============================================================
# 4. SMART PRICE ALERTS  (robust Z-score)
# ============================================================

@lru_cache(maxsize=1)
def price_alerts():
    """Detect price spikes / drops across all districts."""
    df = load_prices()
    alerts = []
    for product in df["product"].unique():
        sub = df[df["product"] == product]
        if len(sub) < 3:
            continue
        med = float(sub["price_bdt"].median())
        mad = float(np.median(np.abs(sub["price_bdt"] - med)))
        scale = mad * 1.4826 if mad > 0 else float(sub["price_bdt"].std())
        if scale <= 0:
            continue
        lbl = FOODS[product]["label"] if product in FOODS else product
        for _, r in sub.iterrows():
            z = (r["price_bdt"] - med) / scale
            if abs(z) <= 1.5:
                continue
            pct = round((r["price_bdt"] - med) / med * 100, 1)
            if z > 2:
                icon = "🔴 Spike"
            elif z > 0:
                icon = "🟠 High"
            elif z > -2:
                icon = "🟢 Low"
            else:
                icon = "🔵 Very low"
            alerts.append(dict(
                product=product, label=lbl, district=r["district"],
                division=r["division"], price=r["price_bdt"],
                national_median=round(med, 1), z_score=round(z, 2),
                pct_diff=pct, direction=icon,
                severity="critical" if abs(z) > 2.5 else ("high" if abs(z) > 2 else "medium"),
            ))
    return sorted(alerts, key=lambda a: -abs(a["z_score"]))
  