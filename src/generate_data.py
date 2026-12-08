"""
Generate the synthetic raw data for the NovaCart e-commerce analytics project.

The output mimics what an analyst usually receives from an operational system:
five flat extracts, with realistic business dynamics (growth, seasonality,
promo spikes, repeat purchase behaviour) and a realistic amount of mess
(duplicates, inconsistent labels, missing values, mixed date formats).

Run:  python src/generate_data.py
Out:  data/raw/*.csv
"""

from __future__ import annotations

import csv
import math
import random
from datetime import date, datetime, timedelta
from pathlib import Path

RANDOM_SEED = 42
START_DATE = date(2024, 1, 1)          # first day of the analysis window
END_DATE = date(2026, 9, 30)           # last day of the analysis window
LEGACY_START = date(2022, 7, 1)        # the store already had customers before the window

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

rng = random.Random(RANDOM_SEED)

# --------------------------------------------------------------------------
# Reference data
# --------------------------------------------------------------------------

CATEGORIES = {
    # category: (subcategories, price_low, price_high, margin)
    "Electronics": (["Headphones", "Smart Watch", "Speaker", "Accessories"], 29, 399, 0.22),
    "Home & Living": (["Kitchen", "Bedding", "Lighting", "Storage"], 12, 180, 0.42),
    "Fashion": (["Men Apparel", "Women Apparel", "Footwear", "Bags"], 15, 160, 0.52),
    "Beauty": (["Skincare", "Haircare", "Makeup", "Fragrance"], 8, 95, 0.58),
    "Sports": (["Fitness", "Outdoor", "Cycling", "Team Sports"], 18, 260, 0.38),
    "Toys & Baby": (["Toys", "Baby Care", "Learning"], 9, 120, 0.45),
    "Books & Media": (["Books", "Stationery", "Games"], 5, 60, 0.35),
    "Grocery": (["Snacks", "Beverages", "Health Food"], 4, 45, 0.25),
}

BRANDS = [
    "Aurora", "Nordvik", "Luma", "Kestrel", "Pavo", "Verity", "Orbit",
    "Marlowe", "Sable", "Juniper", "Castor", "Halcyon",
]

CHANNELS = [
    # name, share of new customers, paid?, base CPC, retention multiplier
    ("Paid Search", 0.24, True, 0.95, 1.00),
    ("Paid Social", 0.22, True, 0.62, 0.82),
    ("Organic Search", 0.18, False, 0.0, 1.22),
    ("Email", 0.11, False, 0.0, 1.35),
    ("Direct", 0.10, False, 0.0, 1.28),
    ("Affiliate", 0.09, True, 0.48, 0.90),
    ("Influencer", 0.06, True, 1.35, 0.75),
]

COUNTRIES = [
    ("United States", ["New York", "Los Angeles", "Chicago", "Houston", "Seattle", "Austin"], 0.46),
    ("United Kingdom", ["London", "Manchester", "Birmingham", "Leeds"], 0.16),
    ("Germany", ["Berlin", "Munich", "Hamburg", "Cologne"], 0.12),
    ("Australia", ["Sydney", "Melbourne", "Brisbane", "Perth"], 0.10),
    ("Canada", ["Toronto", "Vancouver", "Montreal"], 0.09),
    ("Singapore", ["Singapore"], 0.07),
]

DEVICES = [("Mobile", 0.62), ("Desktop", 0.30), ("Tablet", 0.08)]
PAYMENTS = [("Credit Card", 0.44), ("PayPal", 0.22), ("Apple Pay", 0.16),
            ("Bank Transfer", 0.10), ("Cash on Delivery", 0.08)]
RETURN_REASONS = [("Wrong size", 0.31), ("Damaged on arrival", 0.19),
                  ("Not as described", 0.22), ("Changed mind", 0.20),
                  ("Late delivery", 0.08)]
COUPONS = [("WELCOME10", 0.10), ("FREESHIP", 0.0), ("SAVE15", 0.15),
           ("BF25", 0.25), ("VIP20", 0.20), ("APP5", 0.05)]

FIRST_NAMES = """James Mary Robert Patricia John Jennifer Michael Linda David Elizabeth William Barbara
Richard Susan Joseph Jessica Thomas Sarah Charles Karen Daniel Nancy Matthew Lisa Anthony Betty Mark
Margaret Donald Sandra Steven Ashley Paul Kimberly Andrew Emily Joshua Donna Kenneth Michelle Kevin Carol
Brian Amanda George Dorothy Timothy Melissa Ronald Deborah Minh Linh Hiroshi Yuki Chen Wei Priya Arjun
Sofia Lucas Emma Noah Olivia Liam Ava Ethan Mia Lukas Anna Felix Clara""".split()

LAST_NAMES = """Smith Johnson Williams Brown Jones Garcia Miller Davis Rodriguez Martinez Hernandez Lopez
Gonzalez Wilson Anderson Thomas Taylor Moore Jackson Martin Lee Perez Thompson White Harris Sanchez Clark
Ramirez Lewis Robinson Walker Young Allen King Wright Scott Torres Nguyen Hill Flores Green Adams Nelson
Baker Hall Rivera Campbell Mitchell Carter Roberts Tran Pham Kim Park Chen Wang Zhang Mueller Schmidt
Schneider Fischer Weber Rossi Bianchi Silva Santos""".split()


def weighted_choice(options):
    """options = [(value, weight), ...]"""
    values = [o[0] for o in options]
    weights = [o[1] for o in options]
    return rng.choices(values, weights=weights, k=1)[0]


def daterange(start: date, end: date):
    cur = start
    while cur <= end:
        yield cur
        cur += timedelta(days=1)


# --------------------------------------------------------------------------
# Demand model: trend x seasonality x weekday x promo
# --------------------------------------------------------------------------

def promo_multiplier(d: date) -> float:
    """Black Friday / Cyber Monday / 11.11 / Boxing week / mid-year sale."""
    if d.month == 11 and 24 <= d.day <= 30:
        return 2.9
    if d.month == 11 and d.day == 11:
        return 2.1
    if d.month == 12 and 1 <= d.day <= 3:
        return 1.9
    if d.month == 12 and 20 <= d.day <= 24:
        return 1.6
    if d.month == 7 and 8 <= d.day <= 13:   # mid-year sale
        return 1.7
    if d.month == 1 and d.day <= 5:
        return 1.3
    return 1.0


def seasonality(d: date) -> float:
    """Calendar seasonality: strong Q4, soft Feb, mild summer dip."""
    base = {1: 0.92, 2: 0.82, 3: 0.95, 4: 0.98, 5: 1.02, 6: 0.97,
            7: 1.05, 8: 0.96, 9: 1.00, 10: 1.08, 11: 1.30, 12: 1.22}[d.month]
    return base


def weekday_factor(d: date) -> float:
    return {0: 1.05, 1: 1.03, 2: 1.00, 3: 1.01, 4: 0.98, 5: 0.88, 6: 0.93}[d.weekday()]


def trend(d: date) -> float:
    """~2.2% compound monthly growth, with a soft patch in mid-2025."""
    months = (d.year - START_DATE.year) * 12 + (d.month - START_DATE.month)
    g = 1.022 ** months
    if date(2025, 5, 1) <= d <= date(2025, 8, 31):
        g *= 0.88          # inventory / supplier issue -> story for the analysis
    return g


def demand_index(d: date) -> float:
    return trend(d) * seasonality(d) * weekday_factor(d) * promo_multiplier(d)


# --------------------------------------------------------------------------
# Products
# --------------------------------------------------------------------------

def build_products():
    products = []
    pid = 1000
    for category, (subcats, lo, hi, margin) in CATEGORIES.items():
        n = rng.randint(22, 34)
        for _ in range(n):
            pid += 1
            sub = rng.choice(subcats)
            brand = rng.choice(BRANDS)
            # lognormal-ish price inside the category band
            u = rng.betavariate(2, 4)
            price = round(lo + (hi - lo) * u, 2)
            price = round(price - 0.01, 2) if price > 20 else price
            cost = round(price * (1 - margin) * rng.uniform(0.92, 1.08), 2)
            products.append({
                "product_id": f"P{pid}",
                "product_name": f"{brand} {sub} {rng.choice(['Pro','Lite','Classic','Max','Essential','Studio','Go'])} {rng.randint(1,9)}",
                "category": category,
                "subcategory": sub,
                "brand": brand,
                "unit_cost": cost,
                "list_price": price,
                "launch_date": (START_DATE + timedelta(days=rng.randint(-420, 600))).isoformat(),
                "is_active": 1 if rng.random() > 0.08 else 0,
            })
    # Popularity follows a Zipf-like curve: a handful of hero SKUs sell a lot,
    # the long tail barely moves. Exponent 0.6 puts the #1 SKU near 4-5% of units
    # and the top 20 SKUs near a third of revenue, which is typical for retail.
    ranks = list(range(1, len(products) + 1))
    rng.shuffle(ranks)
    weights = [(1.0 / r ** 0.6) * rng.lognormvariate(0, 0.25) for r in ranks]
    return products, weights


# --------------------------------------------------------------------------
# Customers
# --------------------------------------------------------------------------

def build_customers(n_new: int, n_legacy: int):
    """n_legacy customers signed up before the analysis window (existing base),
    n_new customers are acquired during the window itself."""
    customers = []
    legacy_days = list(daterange(LEGACY_START, START_DATE - timedelta(days=1)))
    legacy_w = [1.0 + 0.9 * i / len(legacy_days) for i in range(len(legacy_days))]
    window_days = list(daterange(START_DATE, END_DATE))
    window_w = [demand_index(d) for d in window_days]

    signup_days = rng.choices(legacy_days, weights=legacy_w, k=n_legacy)
    signup_days += rng.choices(window_days, weights=window_w, k=n_new)
    signup_days.sort()

    for i, sd in enumerate(signup_days, start=1):
        country, cities, _ = weighted_choice([(c, c[2]) for c in COUNTRIES])
        first, last = rng.choice(FIRST_NAMES), rng.choice(LAST_NAMES)
        channel = weighted_choice([(c[0], c[1]) for c in CHANNELS])
        customers.append({
            "customer_id": f"C{100000 + i}",
            "first_name": first,
            "last_name": last,
            "email": f"{first.lower()}.{last.lower()}{rng.randint(1, 9999)}@{rng.choice(['gmail.com','outlook.com','yahoo.com','proton.me','icloud.com'])}",
            "gender": weighted_choice([("F", 0.52), ("M", 0.44), ("Other", 0.04)]),
            "birth_year": int(rng.triangular(1960, 2006, 1994)),
            "country": country,
            "city": rng.choice(cities),
            "signup_date": sd.isoformat(),
            "acquisition_channel": channel,
            "is_newsletter_subscriber": 1 if rng.random() < 0.46 else 0,
        })
    return customers


# --------------------------------------------------------------------------
# Orders + order items
# --------------------------------------------------------------------------

def build_orders(customers, products, prod_weights):
    channel_retention = {c[0]: c[4] for c in CHANNELS}
    orders, items = [], []
    order_seq = 500000
    item_seq = 0

    for cust in customers:
        signup = date.fromisoformat(cust["signup_date"])
        # customer "quality": how many orders they will place
        base_orders = rng.paretovariate(1.6)
        base_orders *= channel_retention[cust["acquisition_channel"]]
        if signup < START_DATE:               # longer tenure -> more lifetime orders
            base_orders *= rng.uniform(1.6, 2.6)
        n_orders = max(1, min(26, int(round(base_orders))))

        current = signup
        for k in range(n_orders):
            if k > 0:
                # inter-purchase time shrinks slightly for loyal customers
                gap = int(rng.expovariate(1 / (55 - min(k, 6) * 4)) + rng.randint(2, 9))
                current = current + timedelta(days=max(3, gap))
            if current > END_DATE:
                break
            if current < START_DATE:
                continue        # happened before the analysis window: not extracted
            # thin out orders on low-demand days so seasonality shows up
            if rng.random() > min(1.0, demand_index(current) / 2.4):
                continue

            order_seq += 1
            order_id = f"ORD{order_seq}"
            ts = datetime.combine(current, datetime.min.time()) + timedelta(
                hours=int(rng.triangular(7, 23, 20)), minutes=rng.randint(0, 59))

            # Returning customers browse other channels than the one that acquired them
            if k == 0:
                order_channel = cust["acquisition_channel"]
            else:
                order_channel = weighted_choice(
                    [("Direct", 0.30), ("Email", 0.24), ("Organic Search", 0.21),
                     ("Paid Search", 0.12), ("Paid Social", 0.08), ("Affiliate", 0.05)])

            device = weighted_choice(DEVICES)
            n_lines = weighted_choice([(1, 0.46), (2, 0.27), (3, 0.15), (4, 0.08), (5, 0.04)])
            chosen = rng.choices(range(len(products)), weights=prod_weights, k=n_lines)

            gross = 0.0
            line_rows = []
            for idx in set(chosen):
                p = products[idx]
                qty = weighted_choice([(1, 0.72), (2, 0.19), (3, 0.06), (4, 0.03)])
                # promo-day discounting at the line level
                price = p["list_price"]
                if promo_multiplier(current) > 1.4 and rng.random() < 0.7:
                    price = round(price * rng.uniform(0.70, 0.90), 2)
                elif rng.random() < 0.18:
                    price = round(price * rng.uniform(0.88, 0.97), 2)
                item_seq += 1
                line_rows.append({
                    "order_item_id": f"OI{900000 + item_seq}",
                    "order_id": order_id,
                    "product_id": p["product_id"],
                    "quantity": qty,
                    "unit_price": price,
                    "unit_cost": p["unit_cost"],
                })
                gross += price * qty

            # order-level coupon
            coupon, coupon_pct = "", 0.0
            if rng.random() < (0.55 if promo_multiplier(current) > 1.4 else 0.26):
                coupon, coupon_pct = weighted_choice([(c, 1) for c in COUPONS])
            discount = round(gross * coupon_pct, 2)
            shipping = 0.0 if (gross - discount) > 60 or coupon == "FREESHIP" else round(rng.choice([4.99, 6.99, 9.99]), 2)

            status = weighted_choice([("completed", 0.875), ("returned", 0.068), ("cancelled", 0.057)])
            reason = weighted_choice(RETURN_REASONS) if status == "returned" else ""

            orders.append({
                "order_id": order_id,
                "customer_id": cust["customer_id"],
                "order_ts": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "order_status": status,
                "order_channel": order_channel,
                "device": device,
                "payment_method": weighted_choice(PAYMENTS),
                "country": cust["country"],
                "city": cust["city"],
                "coupon_code": coupon,
                "discount_amount": discount,
                "shipping_fee": shipping,
                "return_reason": reason,
            })
            items.extend(line_rows)
    return orders, items


# --------------------------------------------------------------------------
# Marketing spend + web sessions (daily, by channel)
# --------------------------------------------------------------------------

def build_marketing_and_sessions(orders):
    orders_by_day_channel = {}
    for o in orders:
        d = o["order_ts"][:10]
        orders_by_day_channel[(d, o["order_channel"])] = orders_by_day_channel.get((d, o["order_channel"]), 0) + 1

    spend_rows, session_rows = [], []
    for d in daterange(START_DATE, END_DATE):
        di = demand_index(d)
        for name, share, is_paid, cpc, _ in CHANNELS:
            n_orders = orders_by_day_channel.get((d.isoformat(), name), 0)
            # sessions scale with demand and channel share, with noise
            sessions = int(max(5, rng.gauss(900 * share * di, 60 * share * di + 8)))
            conv = max(0.004, rng.gauss(0.021 if is_paid else 0.030, 0.003))
            if n_orders:
                sessions = max(sessions, int(n_orders / conv))
            product_views = int(sessions * rng.uniform(0.52, 0.68))
            add_to_cart = int(product_views * rng.uniform(0.22, 0.34))
            checkout_start = int(add_to_cart * rng.uniform(0.44, 0.58))
            for device, dshare in DEVICES:
                session_rows.append({
                    "session_date": d.isoformat(),
                    "channel": name,
                    "device": device,
                    "sessions": int(sessions * dshare),
                    "product_views": int(product_views * dshare),
                    "add_to_cart": int(add_to_cart * dshare),
                    "checkout_start": int(checkout_start * dshare),
                })
            if is_paid:
                clicks = int(sessions * rng.uniform(0.86, 0.97))
                this_cpc = cpc * rng.uniform(0.85, 1.2) * (1.25 if promo_multiplier(d) > 1.4 else 1.0)
                spend_rows.append({
                    "spend_date": d.isoformat(),
                    "channel": name,
                    "campaign": f"{name.split()[0].lower()}_{'brand' if rng.random() < 0.4 else 'prospecting'}_{d.strftime('%Y%m')}",
                    "impressions": int(clicks * rng.uniform(22, 60)),
                    "clicks": clicks,
                    "spend": round(clicks * this_cpc, 2),
                })
    return spend_rows, session_rows


# --------------------------------------------------------------------------
# Inject realistic data-quality problems into the RAW extracts only
# --------------------------------------------------------------------------

def dirty_customers(customers):
    out = [dict(c) for c in customers]
    for c in out:
        r = rng.random()
        if r < 0.06:                              # mixed date format
            d = date.fromisoformat(c["signup_date"])
            c["signup_date"] = d.strftime("%d/%m/%Y")
        if rng.random() < 0.05:                   # missing city
            c["city"] = ""
        if rng.random() < 0.04:                   # missing gender
            c["gender"] = ""
        if rng.random() < 0.05:                   # inconsistent country label
            c["country"] = c["country"].upper()
        if rng.random() < 0.04:                   # stray whitespace
            c["email"] = f"  {c['email'].upper()}  "
        if rng.random() < 0.03:                   # channel label drift
            c["acquisition_channel"] = c["acquisition_channel"].lower().replace(" ", "_")
        if rng.random() < 0.012:                  # impossible birth year
            c["birth_year"] = rng.choice([1899, 2031, 0])
    # internal test accounts that must be excluded from analysis
    for i in range(14):
        base = dict(out[rng.randrange(len(out))])
        base["customer_id"] = f"C9{90000 + i}"
        base["email"] = f"qa.test{i}@novacart-internal.test"
        out.append(base)
    # exact duplicate customer rows (a classic export bug)
    for _ in range(int(len(out) * 0.008)):
        out.append(dict(out[rng.randrange(len(out))]))
    rng.shuffle(out)
    return out


def dirty_orders(orders):
    out = [dict(o) for o in orders]
    for o in out:
        if rng.random() < 0.04:
            o["order_status"] = o["order_status"].upper()
        if rng.random() < 0.03:
            o["order_channel"] = f" {o['order_channel']} "
        if rng.random() < 0.02:
            o["payment_method"] = o["payment_method"].lower()
        if rng.random() < 0.015:
            o["discount_amount"] = ""          # missing instead of 0
    for _ in range(int(len(out) * 0.012)):     # duplicated order rows
        out.append(dict(out[rng.randrange(len(out))]))
    rng.shuffle(out)
    return out


def dirty_items(items):
    out = [dict(i) for i in items]
    for i in out:
        if rng.random() < 0.004:
            i["quantity"] = -i["quantity"]      # data entry / refund artefact
        if rng.random() < 0.003:
            i["unit_price"] = 0.0
    for _ in range(int(len(out) * 0.01)):
        out.append(dict(out[rng.randrange(len(out))]))
    rng.shuffle(out)
    return out


def write_csv(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"  {str(path.relative_to(ROOT)):<42} {len(rows):>8,} rows")


def main():
    print("Generating NovaCart raw extracts ...")
    products, weights = build_products()
    customers = build_customers(n_new=16000, n_legacy=7000)
    orders, items = build_orders(customers, products, weights)
    spend, sessions = build_marketing_and_sessions(orders)

    write_csv(RAW / "products.csv", products)
    write_csv(RAW / "customers.csv", dirty_customers(customers))
    write_csv(RAW / "orders.csv", dirty_orders(orders))
    write_csv(RAW / "order_items.csv", dirty_items(items))
    write_csv(RAW / "marketing_spend.csv", spend)
    write_csv(RAW / "web_sessions.csv", sessions)
    print("Done.")


if __name__ == "__main__":
    main()
