import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

pd.set_option("display.max_columns", None)

RAW_PATH = "data/raw/cot_legacy_raw.csv"

CODES = {
    "097741": "JPY",
    "099741": "EUR",
    "096742": "GBP",
    "092741": "CHF",
    "232741": "AUD",
    "112741": "NZD",
    "090741": "CAD",
}

if Path(RAW_PATH).exists():
    print("Lecture du fichier COT existant")
    cot_raw = pd.read_csv(RAW_PATH, dtype={"CFTC Contract Market Code": str}, low_memory=False)
else:
    print("Téléchargement des rapports COT")
    cot_list = []
    for year in range(2003, 2027):
        url = f"https://www.cftc.gov/files/dea/history/deacot{year}.zip"
        cot_yearly = pd.read_csv(url, compression="zip", dtype={"CFTC Contract Market Code": str},
                                 low_memory=False, storage_options={"User-Agent": "Mozilla/5.0"})
        print(year, cot_yearly["As of Date in Form YYYY-MM-DD"].min(), cot_yearly["As of Date in Form YYYY-MM-DD"].max())
        cot_list.append(cot_yearly)
    cot_raw = pd.concat(cot_list)
    cot_raw.to_csv(RAW_PATH, index=False)

print(cot_raw.shape)

cot_fx = cot_raw[["As of Date in Form YYYY-MM-DD",
                  "CFTC Contract Market Code",
                  "Open Interest (All)",
                  "Noncommercial Positions-Long (All)",
                  "Noncommercial Positions-Short (All)"]].copy()
cot_fx.columns = ["date", "code", "open_interest", "spec_long", "spec_short"]

cot_fx["code"] = cot_fx["code"].astype(str).str.strip().str.zfill(6)
cot_fx = cot_fx[cot_fx["code"].isin(CODES.keys())]
cot_fx["currency"] = cot_fx["code"].map(CODES)
cot_fx["date"] = pd.to_datetime(cot_fx["date"])

cot_fx["net_pct"] = (cot_fx["spec_long"] - cot_fx["spec_short"]) / cot_fx["open_interest"]

net = cot_fx.pivot_table(index="date", columns="currency", values="net_pct", aggfunc="last")
net = net.sort_index()
print(net.tail())

window = 156
z = (net - net.rolling(window, min_periods=104).mean()) / net.rolling(window, min_periods=104).std()

z.index = z.index + pd.Timedelta(days=3)
z_monthly = z.resample("ME").last()
z_monthly = z_monthly.loc["2006-06-30":"2026-01-31"]
z_monthly.to_csv("data/processed/cot_zscores_monthly.csv")

rates = pd.read_csv("data/processed/rates_monthly.csv", index_col=0, parse_dates=True)
ranks = rates.drop(columns="USD").rank(axis=1)
direction = (ranks >= 7).astype(int) - (ranks <= 3).astype(int)

currencies = list(CODES.values())
direction = direction[currencies]
aligned_z = z_monthly[currencies].reindex(direction.index)

active = (direction != 0) & aligned_z.notna()
crowding = (direction * aligned_z)[active].sum(axis=1) / active.sum(axis=1)
crowding.name = "crowding"
print(crowding.describe())

crowding.to_csv("data/processed/crowding_monthly.csv")

episodes = pd.read_csv("data/processed/crash_episodes.csv", parse_dates=["idxmin", "first", "last"])

fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(crowding)
ax.axhline(0, color="black", linewidth=0.8)
for _, row in episodes.iterrows():
    ax.axvspan(row["first"], row["idxmin"], color="red", alpha=0.15)
ax.set_title("Carry crowding index (speculative positioning z-score, red = drawdowns)")
plt.tight_layout()
plt.savefig("figures/crowding_index.png", dpi=150)
plt.show()

print(z_monthly["JPY"].loc["2024-03-31":"2024-09-30"])