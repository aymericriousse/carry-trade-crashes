import pandas as pd
import numpy as np
import yfinance as yf
import statsmodels.api as sm
import matplotlib.pyplot as plt

pd.set_option("display.max_columns", None)

strategy_ret = pd.read_csv("data/processed/strategy_returns.csv", index_col=0, parse_dates=True)["carry_strategy"]
crowding = pd.read_csv("data/processed/crowding_monthly.csv", index_col=0, parse_dates=True)["crowding"]

vix_daily = yf.download("^VIX", start="2006-05-01", end="2026-02-01")["Close"]["^VIX"]
vix = vix_daily.resample("ME").last()
vix.name = "vix"
vix.to_csv("data/processed/vix_monthly.csv")

data = pd.concat([
    strategy_ret,
    crowding.shift(1).rename("crowding_lag"),
    vix.shift(1).rename("vix_lag"),
], axis=1,sort=True)

data["ret_3m"] = (1 + strategy_ret).rolling(3).apply(np.prod, raw=True).shift(-2) - 1
data = data.dropna(subset=["carry_strategy", "crowding_lag", "vix_lag"])
print(data.head())
print(len(data))

print(data[["carry_strategy", "crowding_lag", "vix_lag"]].corr().round(2))

data["quintile"] = pd.qcut(data["crowding_lag"], 5, labels=[1, 2, 3, 4, 5])
bad_threshold = data["carry_strategy"].quantile(0.10)
data["bad_month"] = data["carry_strategy"] < bad_threshold

summary = data.groupby("quintile", observed=True).agg(
    n=("carry_strategy", "count"),
    mean_ret=("carry_strategy", "mean"),
    vol=("carry_strategy", "std"),
    worst=("carry_strategy", "min"),
    bad_freq=("bad_month", "mean"),
    mean_ret_3m=("ret_3m", "mean"),
)
print(summary.round(4))
summary.to_csv("data/processed/crowding_quintiles.csv")

def run_ols(y, X, lags):
    X = sm.add_constant(X)
    return sm.OLS(y, X, missing="drop").fit(cov_type="HAC", cov_kwds={"maxlags": lags})

model_1 = run_ols(data["carry_strategy"], data[["crowding_lag"]], 3)
model_2 = run_ols(data["carry_strategy"], data[["crowding_lag", "vix_lag"]], 3)
model_3 = run_ols(data["ret_3m"], data[["crowding_lag", "vix_lag"]], 6)

for name, model in [("1M, crowding only", model_1), ("1M, crowding + VIX", model_2), ("3M, crowding + VIX", model_3)]:
    print(f"\n{name}  (R2 = {model.rsquared:.3f})")
    print(pd.DataFrame({"coef": model.params, "t_stat": model.tvalues, "p_value": model.pvalues}).round(4))

logit = sm.Logit(data["bad_month"].astype(int), sm.add_constant(data[["crowding_lag", "vix_lag"]])).fit(disp=False)
print("\nLogit: probability of a bad month")
print(pd.DataFrame({"coef": logit.params, "z_stat": logit.tvalues, "p_value": logit.pvalues}).round(4))

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4))

(summary["mean_ret"] * 100).plot(kind="bar", ax=ax1)
ax1.axhline(0, color="black", linewidth=0.8)
ax1.set_title("Next-month carry return by crowding quintile (%)")
ax1.set_xlabel("Crowding quintile (1 = least crowded, 5 = most crowded)")

(summary["bad_freq"] * 100).plot(kind="bar", ax=ax2, color="red")
ax2.axhline(10, color="black", linewidth=0.8, linestyle="--")
ax2.set_title("Frequency of bad months by crowding quintile (%)")
ax2.set_xlabel("Crowding quintile (1 = least crowded, 5 = most crowded)")

plt.tight_layout()
plt.savefig("figures/crowding_quintiles.png", dpi=150)
plt.show()