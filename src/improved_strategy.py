import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

pd.set_option("display.max_columns", None)

COST = 0.0005
IS_END = "2016-12-31"
OOS_START = "2017-01-31"

weights = pd.read_csv("data/processed/strategy_weights.csv", index_col=0, parse_dates=True)
carry_ret = pd.read_csv("data/processed/carry_returns.csv", index_col=0, parse_dates=True)
crowding = pd.read_csv("data/processed/crowding_monthly.csv", index_col=0, parse_dates=True)["crowding"]
vix = pd.read_csv("data/processed/vix_monthly.csv", index_col=0, parse_dates=True)["vix"]

signals = pd.DataFrame({
    "crowding_lag": crowding.shift(1),
    "crowding_chg_lag": crowding.diff(3).shift(1),
    "vix_lag": vix.shift(1),
}).reindex(weights.index)

in_sample = signals.loc[:IS_END]
crowd_high = in_sample["crowding_lag"].quantile(0.80)
crowd_drop = in_sample["crowding_chg_lag"].quantile(0.20)
vix_high = in_sample["vix_lag"].quantile(0.80)
print(f"Thresholds: crowding > {crowd_high:.2f}, crowding change < {crowd_drop:.2f}, VIX > {vix_high:.1f}")

exposure = pd.DataFrame(index=weights.index)
exposure["base"] = 1.0
exposure["crowding_level"] = np.where(signals["crowding_lag"] > crowd_high, 0.0, 1.0)
exposure["crowding_unwind"] = np.where(signals["crowding_chg_lag"] < crowd_drop, 0.0, 1.0)
exposure["vix"] = np.where(signals["vix_lag"] > vix_high, 0.0, 1.0)
exposure["vix_or_unwind"] = np.where(
    (signals["vix_lag"] > vix_high) | (signals["crowding_chg_lag"] < crowd_drop), 0.0, 1.0)


def backtest(exp):
    w_eff = weights.mul(exp, axis=0)
    gross = (w_eff * carry_ret).sum(axis=1)
    turnover = w_eff.diff().abs().sum(axis=1)
    turnover.iloc[0] = w_eff.iloc[0].abs().sum()
    net = gross - COST * turnover
    return net, turnover


def metrics(r):
    ann_ret = r.mean() * 12
    ann_vol = r.std() * np.sqrt(12)
    cum = (1 + r).cumprod()
    max_dd = (cum / cum.cummax() - 1).min()
    return pd.Series({
        "ann_return": ann_ret,
        "ann_vol": ann_vol,
        "sharpe": ann_ret / ann_vol,
        "max_dd": max_dd,
        "skew": r.skew(),
    })


net_returns = pd.DataFrame()
turnovers = pd.DataFrame()
for rule in exposure.columns:
    net_returns[rule], turnovers[rule] = backtest(exposure[rule])

periods = {
    "In-sample 2006-2016": net_returns.loc[:IS_END],
    "Out-of-sample 2017-2026": net_returns.loc[OOS_START:],
}

results = []
for period_name, period_returns in periods.items():
    for rule in net_returns.columns:
        row = metrics(period_returns[rule]).to_dict()
        row["time_invested"] = exposure.loc[period_returns.index, rule].mean()
        row["period"] = period_name
        row["rule"] = rule
        results.append(row)

results = pd.DataFrame(results).set_index(["period", "rule"])
print(results.round(3))
results.to_csv("data/processed/improved_strategy_results.csv")

print("\nAverage monthly turnover:")
print(turnovers.mean().round(3))

net_returns.to_csv("data/processed/improved_strategy_returns.csv")

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))

(1 + net_returns.loc[:IS_END]).cumprod().plot(ax=ax1)
ax1.set_title("In-sample 2006-2016 (net of costs, base 1)")
ax1.axhline(1, color="black", linewidth=0.8)

(1 + net_returns.loc[OOS_START:]).cumprod().plot(ax=ax2)
ax2.set_title("Out-of-sample 2017-2026 (net of costs, base 1)")
ax2.axhline(1, color="black", linewidth=0.8)

for ax in (ax1, ax2):
    ax.set_xlabel("")
    ax.legend(title="Rule")

plt.tight_layout()
plt.savefig("figures/improved_strategy.png", dpi=150)
plt.show()