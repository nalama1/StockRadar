"""
generate_data.py

1) Generates 3 synthetic CSV sources (products, sales 2025-2026, inventory).
2) Joins them by product_id and computes the inventory metrics.
3) Writes web/data.json, which the dashboard reads.

Each product now stores bilingual fields:
  name_es / name_en, category_es / category_en,
  recommendation_es / recommendation_en.

Internal status values (no_sales, stockout_risk, overstock, ok) never change.
All calculations are done by code; AI never computes numbers.

Usage:
    python generate_data.py              # rule-based recommendations
    python generate_data.py --bedrock    # recommendations written by Amazon Bedrock
"""
import argparse
import json
import os
import random
from datetime import date, timedelta

import numpy as np
import pandas as pd

random.seed(42)
np.random.seed(42)

TODAY = date(2026, 12, 12)  # fixed so results are reproducible
START = date(2025, 1, 1)
DATA_DIR = "data"
WEB_DIR = "web"

# Thresholds (in days of coverage)
LOW_COVERAGE = 7
HIGH_COVERAGE = 45
NO_SALES_DAYS = 30
TARGET_DAYS = 30  # ideal stock = 30 days of sales

# Bilingual category map: internal key -> (es, en)
CATEGORY_NAMES = {
    "Lácteos":           ("Lácteos",          "Dairy"),
    "Granos":            ("Granos",            "Grains"),
    "Abarrotes":         ("Abarrotes",         "Groceries"),
    "Bebidas":           ("Bebidas",           "Beverages"),
    "Limpieza":          ("Limpieza",          "Cleaning"),
    "Cuidado personal":  ("Cuidado personal",  "Personal Care"),
    "Panadería":         ("Panadería",         "Bakery"),
}

# name, category key, unit cost (USD), base daily units, behavior
# name_en is provided as the 6th element
CATALOG = [
    ("Leche entera 1L",        "Lácteos",          0.85, 40, "declining",  "Whole Milk 1L"),
    ("Yogur natural 1L",       "Lácteos",          1.60, 18, "normal",     "Natural Yogurt 1L"),
    ("Queso fresco 500g",      "Lácteos",          3.20, 10, "stockout",   "Fresh Cheese 500g"),
    ("Mantequilla 250g",       "Lácteos",          2.40,  6, "normal",     "Butter 250g"),
    ("Arroz 2kg",              "Granos",           2.10, 35, "normal",     "Rice 2kg"),
    ("Fideos 400g",            "Granos",           0.95, 22, "overstock",  "Pasta 400g"),
    ("Lenteja 500g",           "Granos",           1.30,  8, "dead",       "Lentils 500g"),
    ("Avena 400g",             "Granos",           1.45,  9, "declining",  "Oats 400g"),
    ("Aceite 1L",              "Abarrotes",        3.40, 20, "stockout",   "Cooking Oil 1L"),
    ("Azúcar 2kg",             "Abarrotes",        1.90, 25, "normal",     "Sugar 2kg"),
    ("Sal 1kg",                "Abarrotes",        0.60, 12, "normal",     "Salt 1kg"),
    ("Atún en lata",           "Abarrotes",        1.25, 30, "normal",     "Canned Tuna"),
    ("Mermelada 300g",         "Abarrotes",        2.00,  5, "dead",       "Jam 300g"),
    ("Salsa de tomate 400g",   "Abarrotes",        1.50, 14, "overstock",  "Tomato Sauce 400g"),
    ("Gaseosa cola 2L",        "Bebidas",          1.70, 45, "normal",     "Cola Soda 2L"),
    ("Agua 600ml",             "Bebidas",          0.40, 60, "normal",     "Water 600ml"),
    ("Jugo de naranja 1L",     "Bebidas",          1.80, 16, "declining",  "Orange Juice 1L"),
    ("Cerveza 330ml",          "Bebidas",          0.90, 38, "normal",     "Beer 330ml"),
    ("Té helado 500ml",        "Bebidas",          1.10, 12, "dead",       "Iced Tea 500ml"),
    ("Energizante 250ml",      "Bebidas",          1.35, 10, "overstock",  "Energy Drink 250ml"),
    ("Detergente 1kg",         "Limpieza",         3.10, 15, "normal",     "Detergent 1kg"),
    ("Jabón de platos",        "Limpieza",         1.20, 18, "stockout",   "Dish Soap"),
    ("Cloro 1L",               "Limpieza",         1.00, 11, "normal",     "Bleach 1L"),
    ("Papel higiénico x12",    "Limpieza",         5.50, 20, "overstock",  "Toilet Paper x12"),
    ("Ambientador aerosol",    "Limpieza",         2.80,  4, "dead",       "Air Freshener Spray"),
    ("Shampoo 400ml",          "Cuidado personal", 3.60,  9, "normal",     "Shampoo 400ml"),
    ("Pasta dental 100ml",     "Cuidado personal", 1.90, 17, "normal",     "Toothpaste 100ml"),
    ("Desodorante roll-on",    "Cuidado personal", 2.50,  7, "declining",  "Roll-on Deodorant"),
    ("Pan de molde",           "Panadería",        1.75, 28, "stockout",   "Sliced Bread"),
    ("Galletas de sal",        "Panadería",        0.85, 24, "normal",     "Saltine Crackers"),
]


def demand_factor(d, behavior):
    """Multiplier applied to the base daily demand for a given date."""
    f = 1.0
    if d.weekday() >= 5:
        f *= 1.2  # weekends sell more
    if d.month == 12:
        f *= 1.3
    elif d.month == 11:
        f *= 1.1
    if d.year == 2026:
        if behavior == "declining":
            f *= max(0.3, 1 - 0.0018 * d.timetuple().tm_yday)
        elif behavior == "dead" and d > TODAY - timedelta(days=45):
            f = 0.0  # stopped selling 45 days ago
        else:
            f *= 1.05
    return f


def stock_for(base, behavior):
    """Current stock according to the product behavior."""
    mult = {
        "normal":   random.uniform(15, 35),
        "stockout": random.uniform(1, 4),
        "overstock": random.uniform(90, 140),
        "declining": 60,
        "dead":      50,
    }[behavior]
    return int(base * mult)


def build_sources():
    """Create the 3 CSV sources and return them as DataFrames.

    products.csv contains exactly 4 columns: product_id, name, category, cost.
    Bilingual fields (name_en, category_es, category_en) live in CATALOG /
    CATEGORY_NAMES and are injected into data.json by compute_metrics().
    """
    os.makedirs(DATA_DIR, exist_ok=True)

    products, inventory = [], []
    for i, row in enumerate(CATALOG, start=1):
        name_es, category, cost, base, behavior, _name_en = row
        pid = f"P{i:03d}"
        # CSV gets only the original 4 columns
        products.append({
            "product_id": pid,
            "name":       name_es,
            "category":   category,
            "cost":       cost,
        })
        inventory.append({"product_id": pid, "stock": stock_for(base, behavior)})

    sales_rows = []
    d = START
    while d <= TODAY:
        for i, row in enumerate(CATALOG, start=1):
            _, _, _, base, behavior, _ = row
            units = int(np.random.poisson(base * demand_factor(d, behavior)))
            if units > 0:
                sales_rows.append({
                    "date": d.isoformat(),
                    "product_id": f"P{i:03d}",
                    "units": units,
                })
        d += timedelta(days=1)

    products_df  = pd.DataFrame(products)
    sales_df     = pd.DataFrame(sales_rows)
    inventory_df = pd.DataFrame(inventory)

    products_df.to_csv(f"{DATA_DIR}/products.csv", index=False)
    sales_df.to_csv(f"{DATA_DIR}/sales.csv", index=False)
    inventory_df.to_csv(f"{DATA_DIR}/inventory.csv", index=False)
    return products_df, sales_df, inventory_df


# ---------------------------------------------------------------------------
# Rule-based recommendations — both languages
# ---------------------------------------------------------------------------

def rule_based_recommendation_es(p: dict) -> str:
    """Spanish rule-based recommendation. Numbers always come from code."""
    status = p["status"]
    name   = p["name_es"]
    if status == "no_sales":
        return (
            f"Lleva {p['days_without_sales']} días sin ventas. Haz una promoción o "
            f"devuélvelo al proveedor para liberar ${p['tied_capital']:,.0f}."
        )
    if status == "stockout_risk":
        days = round(p["coverage_days"])
        unit = "día" if days == 1 else "días"
        return (
            f"Se agota en {days} {unit}. "
            f"Compra {p['suggested_purchase']} unidades esta semana."
        )
    if status == "overstock":
        return (
            f"Tiene stock para {p['coverage_days']:.0f} días. No compres más y considera "
            f"una promoción para liberar ${p['tied_capital']:,.0f}."
        )
    # ok
    text = "Stock saludable. No requiere acción."
    if p["yoy_change_pct"] is not None and p["yoy_change_pct"] <= -30:
        text += f" Sus ventas cayeron {abs(p['yoy_change_pct']):.0f}% frente a 2025."
    return text


def rule_based_recommendation_en(p: dict) -> str:
    """English rule-based recommendation. Numbers always come from code."""
    status = p["status"]
    name   = p["name_en"]
    if status == "no_sales":
        return (
            f"No sales for {p['days_without_sales']} days. Run a promotion or "
            f"return to supplier to free up ${p['tied_capital']:,.0f}."
        )
    if status == "stockout_risk":
        days = round(p["coverage_days"])
        unit = "day" if days == 1 else "days"
        return (
            f"Runs out in {days} {unit}. "
            f"Order {p['suggested_purchase']} units this week."
        )
    if status == "overstock":
        return (
            f"Stock covers {p['coverage_days']:.0f} days. Stop ordering and consider "
            f"a promotion to free up ${p['tied_capital']:,.0f}."
        )
    # ok
    text = "Healthy stock. No action needed."
    if p["yoy_change_pct"] is not None and p["yoy_change_pct"] <= -30:
        text += f" Sales dropped {abs(p['yoy_change_pct']):.0f}% vs 2025."
    return text


# ---------------------------------------------------------------------------
# Bedrock recommendations (optional)
# ---------------------------------------------------------------------------

def bedrock_recommendation(client, model_id: str, p: dict, lang: str) -> str:
    """
    Ask Amazon Bedrock to phrase the recommendation in the given language.
    Falls back to the rule-based text on any error.
    Numbers are always supplied by the code; the model only rephrases them.
    """
    lang_instruction = (
        "in Spanish" if lang == "es"
        else "in English"
    )
    prompt = (
        f"You are an inventory advisor for a supermarket manager. "
        f"Write ONE short, clear recommendation {lang_instruction} (max 2 sentences). "
        f"Use only these facts and do not invent numbers.\n"
        f"Product: {p['name_es'] if lang == 'es' else p['name_en']}\n"
        f"Status: {p['status']}\n"
        f"Days of coverage: {p['coverage_days']}\n"
        f"Days without sales: {p['days_without_sales']}\n"
        f"Change vs 2025 (%): {p['yoy_change_pct']}\n"
        f"Tied-up capital (USD): {p['tied_capital']}\n"
        f"Suggested purchase (units): {p['suggested_purchase']}"
    )
    try:
        response = client.converse(
            modelId=model_id,
            messages=[{"role": "user", "content": [{"text": prompt}]}],
            inferenceConfig={"maxTokens": 120, "temperature": 0.3},
        )
        return response["output"]["message"]["content"][0]["text"].strip()
    except Exception as error:
        fallback = rule_based_recommendation_es if lang == "es" else rule_based_recommendation_en
        print(f"  Bedrock failed for {p['name_es']} ({lang}): {error}")
        return fallback(p)


# ---------------------------------------------------------------------------
# Metric computation
# ---------------------------------------------------------------------------

def compute_metrics(products: pd.DataFrame,
                    sales: pd.DataFrame,
                    inventory: pd.DataFrame) -> list[dict]:
    """JOIN the 3 sources by product_id and compute the metrics per product.

    Bilingual fields (name_es, name_en, category_es, category_en) are injected
    here from CATALOG / CATEGORY_NAMES so products.csv stays at 4 columns.
    """
    # Build a lookup: product_id -> (name_es, name_en, category_es, category_en)
    translation_lookup: dict[str, tuple[str, str, str, str]] = {}
    for i, row in enumerate(CATALOG, start=1):
        name_es, category, _cost, _base, _behavior, name_en = row
        pid = f"P{i:03d}"
        translation_lookup[pid] = (
            name_es,
            name_en,
            CATEGORY_NAMES[category][0],
            CATEGORY_NAMES[category][1],
        )

    sales = sales.copy()
    sales["date"] = pd.to_datetime(sales["date"])
    today = pd.Timestamp(TODAY)

    # Last 30 days vs the same 30 days of the previous year
    last_30  = sales[sales["date"] > today - pd.Timedelta(days=30)]
    prev_end = today - pd.Timedelta(days=365)
    prev_30  = sales[
        (sales["date"] > prev_end - pd.Timedelta(days=30)) &
        (sales["date"] <= prev_end)
    ]

    units_30   = last_30.groupby("product_id")["units"].sum()
    units_prev = prev_30.groupby("product_id")["units"].sum()
    last_sale  = sales.groupby("product_id")["date"].max()

    # Monthly breakdown for the 2025 vs 2026 chart
    sales["year"]  = sales["date"].dt.year
    sales["month"] = sales["date"].dt.month
    monthly = sales.groupby(["product_id", "year", "month"])["units"].sum()

    df = products.merge(inventory, on="product_id", how="left")

    records = []
    for _, row in df.iterrows():
        pid    = row["product_id"]
        u30    = int(units_30.get(pid, 0))
        uprev  = int(units_prev.get(pid, 0))
        daily_avg     = u30 / 30
        days_without  = int((today - last_sale[pid]).days) if pid in last_sale else 999
        stock         = int(row["stock"])
        coverage      = round(stock / daily_avg, 1) if daily_avg > 0 else None
        ideal_stock   = int(round(daily_avg * TARGET_DAYS))
        excess_units  = max(stock - ideal_stock, 0)
        tied_capital  = round(excess_units * float(row["cost"]), 2)
        suggested_purchase = max(ideal_stock - stock, 0)
        yoy = round((u30 - uprev) / uprev * 100, 1) if uprev > 0 else None

        if days_without >= NO_SALES_DAYS:
            status = "no_sales"
        elif coverage is not None and coverage < LOW_COVERAGE:
            status = "stockout_risk"
        elif coverage is not None and coverage > HIGH_COVERAGE:
            status = "overstock"
        else:
            status = "ok"

        # Inject bilingual fields from the in-script lookup (not from the CSV)
        name_es, name_en, category_es, category_en = translation_lookup[pid]

        records.append({
            "product_id":       pid,
            "name":             row["name"],      # original CSV value (backward compat)
            "name_es":          name_es,
            "name_en":          name_en,
            "category":         row["category"],  # original CSV value (backward compat)
            "category_es":      category_es,
            "category_en":      category_en,
            "cost":             float(row["cost"]),
            "stock":            stock,
            "units_30d":        u30,
            "daily_avg":        round(daily_avg, 2),
            "coverage_days":    coverage,
            "days_without_sales": days_without,
            "yoy_change_pct":   yoy,
            "ideal_stock":      ideal_stock,
            "tied_capital":     tied_capital,
            "suggested_purchase": suggested_purchase,
            "status":           status,
            "monthly_2025": [int(monthly.get((pid, 2025, m), 0)) for m in range(1, 13)],
            "monthly_2026": [int(monthly.get((pid, 2026, m), 0)) for m in range(1, 13)],
        })
    return records


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bedrock", action="store_true",
                        help="use Amazon Bedrock for recommendations")
    parser.add_argument("--model-id", default="us.amazon.nova-micro-v1:0",
                        help="check the exact model ID in your Bedrock console")
    parser.add_argument("--region", default="us-east-1")
    args = parser.parse_args()

    print("1) Generating the 3 CSV sources...")
    products, sales, inventory = build_sources()
    print(f"   products: {len(products)} | sales rows: {len(sales)} | inventory: {len(inventory)}")

    print("2) Joining sources and computing metrics...")
    records = compute_metrics(products, sales, inventory)

    print("3) Writing recommendations (ES + EN)...")
    client = None
    if args.bedrock:
        import boto3
        client = boto3.client("bedrock-runtime", region_name=args.region)

    for p in records:
        if client:
            p["recommendation_es"] = bedrock_recommendation(client, args.model_id, p, "es")
            p["recommendation_en"] = bedrock_recommendation(client, args.model_id, p, "en")
        else:
            p["recommendation_es"] = rule_based_recommendation_es(p)
            p["recommendation_en"] = rule_based_recommendation_en(p)
        # Keep "recommendation" pointing to the Spanish text for backward compatibility
        p["recommendation"] = p["recommendation_es"]

    summary = {
        "as_of":            TODAY.isoformat(),
        "total_products":   len(records),
        "no_sales":         sum(p["status"] == "no_sales"       for p in records),
        "stockout_risk":    sum(p["status"] == "stockout_risk"  for p in records),
        "overstock":        sum(p["status"] == "overstock"      for p in records),
        "ok":               sum(p["status"] == "ok"             for p in records),
        "tied_capital_total": round(sum(p["tied_capital"] for p in records), 2),
    }

    os.makedirs(WEB_DIR, exist_ok=True)
    with open(f"{WEB_DIR}/data.json", "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "products": records}, f, ensure_ascii=False, indent=2)

    print("Done. Summary:")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
