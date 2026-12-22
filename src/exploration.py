
from pathlib import Path
import pandas as pd
import json

# Locate project directories
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"

# Load datasets
orders = pd.read_csv(RAW / "orders.csv")
customers = pd.read_csv(RAW / "customers.csv")
stores = pd.read_csv(RAW / "stores.csv")
riders = pd.read_csv(RAW / "riders.csv")
experiment = pd.read_csv(RAW / "experiment_assignment.csv")
rider_cost = pd.read_csv(RAW / "cost_rider_by_hour.csv")

with open(RAW / "cost_sheet.json") as file:
    cost_sheet = json.load(file)

datasets = {
    "Orders": orders,
    "Customers": customers,
    "Stores": stores,
    "Riders": riders,
    "Experiment": experiment,
    "Rider costs": rider_cost
}

# 1. Dataset inventory
print("\n===== DATASET INVENTORY =====")

for name, df in datasets.items():
    print(f"\n{name}: {df.shape[0]:,} rows, {df.shape[1]} columns")
    print(df.dtypes)

# 2. Missing values
print("\n===== MISSING VALUES =====")
print(orders.isna().sum())

# 3. Duplicate records
print("\n===== DUPLICATE RECORDS =====")
print("Exact duplicates:", orders.duplicated().sum())
print("Repeated order IDs:", orders.duplicated("order_id").sum())

# 4. Order status distribution
print("\n===== ORDER STATUS =====")
print(orders["status"].value_counts())

# 5. City inconsistencies
print("\n===== CITY SPELLINGS =====")
print(orders["city"].value_counts())

# 6. Timestamp inconsistencies
print("\n===== TIMESTAMP ANALYSIS =====")
print(orders["source_system"].value_counts())

utc_mask = orders["created_at"].str.endswith("Z")
print("UTC timestamp rows:", utc_mask.sum())

# 7. Test orders
print("\n===== TEST ORDERS =====")
print(orders["is_test"].value_counts())

# 8. Refund records
print("\n===== REFUND RECORDS =====")

refunds = orders[orders["status"] == "REFUNDED"]

print("Refund rows:", len(refunds))
print("Negative GMV rows:", (orders["gmv"] < 0).sum())
print(refunds[["order_id", "gmv", "status"]].head())

# 9. Store distribution
print("\n===== STORE DISTRIBUTION =====")

print(
    stores.groupby("city").agg(
        total_stores=("store_id", "count"),
        night_stores=("night_enabled", "sum")
    )
)

# 10. Experiment distribution
print("\n===== EXPERIMENT GROUPS =====")
print(experiment["experiment_group"].value_counts())

# 11. Financial configuration
print("\n===== COST SHEET =====")
print(json.dumps(cost_sheet, indent=4))

# 12. Primary key validation
print("\n===== PRIMARY KEY VALIDATION =====")

print("Duplicate customer IDs:",
      customers["customer_id"].duplicated().sum())

print("Duplicate store IDs:",
      stores["store_id"].duplicated().sum())

print("Duplicate rider IDs:",
      riders["rider_id"].duplicated().sum())

print("Duplicate experiment assignments:",
      experiment["customer_id"].duplicated().sum())

print("\nExploratory analysis completed.")
