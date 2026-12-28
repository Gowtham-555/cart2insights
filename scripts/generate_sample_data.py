"""Create a SYNTHETIC 9-table dataset with the same schema as Cart2Insights (for testing the pipeline only)."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(7)


def make(out: Path, n_orders=6000):
    out.mkdir(parents=True, exist_ok=True)
    states = ["SP", "RJ", "MG", "RS", "PR", "BA", "SC", "GO"]
    zips = np.arange(1000, 1400)
    geo = pd.DataFrame({"geolocation_zip_code_prefix": rng.choice(zips, 1500),
                        "geolocation_lat": rng.uniform(-30, -5, 1500), "geolocation_lng": rng.uniform(-55, -35, 1500),
                        "geolocation_city": rng.choice(["Sao Paulo", " rio ", "Belo Horizonte"], 1500),
                        "geolocation_state": rng.choice(states, 1500)})
    cats = ["cama_mesa_banho", "beleza_saude", "esporte_lazer", "informatica_acessorios", "moveis_decoracao",
            "brinquedos", "relogios_presentes", "telefonia", "automotivo", "livros_tecnicos"]
    trans = pd.DataFrame({"product_category_name": cats[:-1],
                          "product_category_name_english": ["bed_bath_table", "health_beauty", "sports_leisure",
                                                            "computers_accessories", "furniture_decor", "toys",
                                                            "watches_gifts", "telephony", "auto"]})
    n_c = int(n_orders * 0.9)
    cust = pd.DataFrame({"customer_id": [f"c{i:06d}" for i in range(n_c)],
                         "customer_unique_id": [f"u{i:06d}" for i in rng.integers(0, int(n_c * 0.93), n_c)],
                         "customer_zip_code_prefix": rng.choice(zips, n_c),
                         "customer_city": rng.choice(["Sao Paulo", "Rio", "Belo Horizonte", "Curitiba"], n_c),
                         "customer_state": rng.choice(states, n_c, p=[.4, .15, .12, .08, .08, .07, .05, .05])})
    sell = pd.DataFrame({"seller_id": [f"s{i:04d}" for i in range(150)],
                         "seller_zip_code_prefix": rng.choice(zips, 150),
                         "seller_city": rng.choice(["sao paulo", "Curitiba"], 150),
                         "seller_state": rng.choice(states, 150)})
    n_p = 800
    prod = pd.DataFrame({"product_id": [f"p{i:05d}" for i in range(n_p)],
                         "product_category_name": rng.choice(cats, n_p),
                         "product_name_lenght": rng.integers(10, 70, n_p).astype(float),
                         "product_description_lenght": rng.integers(50, 2000, n_p).astype(float),
                         "product_photos_qty": rng.integers(1, 8, n_p).astype(float),
                         "product_weight_g": rng.lognormal(6.5, 1, n_p).round(),
                         "product_length_cm": rng.integers(10, 80, n_p).astype(float),
                         "product_height_cm": rng.integers(2, 60, n_p).astype(float),
                         "product_width_cm": rng.integers(5, 60, n_p).astype(float)})
    prod.loc[rng.choice(n_p, 25, replace=False), ["product_category_name", "product_photos_qty"]] = np.nan
    prod.loc[3, "product_weight_g"] = 0

    start = pd.Timestamp("2017-01-01")
    purch = start + pd.to_timedelta(rng.integers(0, 600 * 24 * 3600, n_orders), unit="s")
    status = rng.choice(["delivered", "shipped", "canceled", "unavailable", "invoiced"], n_orders, p=[.93, .02, .03, .01, .01])
    est = purch + pd.to_timedelta(rng.integers(12, 35, n_orders), unit="D")
    delay = rng.normal(-2, 6, n_orders)
    deliv = est + pd.to_timedelta(delay, unit="D")
    deliv = pd.Series(deliv).where(status == "delivered")
    orders = pd.DataFrame({"order_id": [f"o{i:06d}" for i in range(n_orders)],
                           "customer_id": cust["customer_id"].iloc[rng.integers(0, n_c, n_orders)].values,
                           "order_status": status, "order_purchase_timestamp": purch,
                           "order_approved_at": purch + pd.to_timedelta(rng.integers(0, 48, n_orders), unit="h"),
                           "order_delivered_carrier_date": purch + pd.to_timedelta(rng.integers(1, 5, n_orders), unit="D"),
                           "order_delivered_customer_date": deliv, "order_estimated_delivery_date": est})
    orders = orders.drop_duplicates("customer_id")  # one order per customer_id as in the real data
    n_orders = len(orders)

    k = rng.choice([1, 1, 1, 2, 3], n_orders)
    oid = np.repeat(orders["order_id"].values, k)
    items = pd.DataFrame({"order_id": oid, "order_item_id": np.concatenate([np.arange(1, x + 1) for x in k]),
                          "product_id": rng.choice(prod["product_id"], len(oid)),
                          "seller_id": rng.choice(sell["seller_id"], len(oid), p=np.r_[np.full(15, .04), np.full(135, .4 / 135)]),
                          "shipping_limit_date": pd.NaT, "price": rng.lognormal(4.3, .8, len(oid)).round(2),
                          "freight_value": rng.gamma(2, 8, len(oid)).round(2)})
    items = pd.concat([items, items.iloc[:30]])  # duplicates
    items.loc[items.index[:5], "price"] = 0  # invalid prices

    pay = pd.DataFrame({"order_id": orders["order_id"], "payment_sequential": 1,
                        "payment_type": rng.choice(["credit_card", "boleto", "voucher", "debit_card", "not_defined"],
                                                   n_orders, p=[.74, .19, .04, .029, .001]),
                        "payment_installments": rng.integers(0, 10, n_orders),
                        "payment_value": rng.lognormal(4.8, .8, n_orders).round(2)})
    late = (orders["order_delivered_customer_date"] > orders["order_estimated_delivery_date"]).values
    score = np.where(late, rng.choice([1, 2, 3, 4, 5], n_orders, p=[.35, .12, .13, .15, .25]),
                     rng.choice([1, 2, 3, 4, 5], n_orders, p=[.05, .03, .08, .22, .62]))
    rev = pd.DataFrame({"review_id": [f"r{i:06d}" for i in range(n_orders)], "order_id": orders["order_id"],
                        "review_score": score,
                        "review_comment_title": np.where(rng.random(n_orders) < .1, "ok", None),
                        "review_comment_message": np.where(rng.random(n_orders) < .4, "text", None),
                        "review_creation_date": orders["order_purchase_timestamp"] + pd.Timedelta(days=20),
                        "review_answer_timestamp": orders["order_purchase_timestamp"] + pd.Timedelta(days=22)})

    names = {"customers": cust, "geolocation": geo, "order_items": items, "order_payments": pay,
             "order_reviews": rev, "orders": orders, "products": prod, "sellers": sell,
             "product_category_name_translation": trans}
    for n, df in names.items():
        df.to_csv(out / f"olist_{n}_dataset.csv", index=False)
    print(f"Synthetic sample written to {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/sample_raw")
    make(Path(ap.parse_args().out))
