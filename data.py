import pandas as pd

CSV_PATH = "data/bazarbondhu_prices.csv"


def load_prices(path=CSV_PATH):
    """Read the CSV and keep one row per district + product."""
    df = pd.read_csv(path, parse_dates=["price_date"])
    df = df.sort_values("price_date").drop_duplicates(["district", "product"], keep="last")
    return df


def get_price(df, product, district):
    """Return (price, date, source). Falls back district -> AI estimate -> division -> national median."""
    rows = df[df["product"] == product]
    local = rows[rows["district"] == district]
    if not local.empty:
        r = local.iloc[0]
        return float(r["price_bdt"]), r["price_date"].date(), f"{district} (local)"
    try:                                    # AI estimate for a missing price (see ml.py)
        from ml import estimates
        est = estimates().get((district, product))
        if est:
            return float(est), rows["price_date"].max().date(), "AI estimate"
    except Exception:
        pass
    division = df.loc[df["district"] == district, "division"]
    if not division.empty:
        near = rows[rows["division"] == division.iloc[0]]
        if not near.empty:
            return float(near["price_bdt"].median()), near["price_date"].max().date(), f"{division.iloc[0]} division median"
    return float(rows["price_bdt"].median()), rows["price_date"].max().date(), "national median"
