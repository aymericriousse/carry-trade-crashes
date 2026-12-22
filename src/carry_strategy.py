import pandas as pd
import matplotlib.pyplot as plt
pd.set_option("display.max_columns", None)

carry_ret = pd.read_csv("data/processed/carry_returns.csv", index_col=0, parse_dates=True)
rates_mthly = pd.read_csv("data/processed/rates_monthly.csv", index_col=0, parse_dates=True)

signal = rates_mthly.shift(1).drop(columns="USD")
ranks = signal.rank(axis=1)
ranks = ranks.dropna()

long = (ranks >= 7) * (1/3)
short = (ranks <= 3) * (-1/3)
weights = long + short
print(weights.sum(axis=1).head())

contributions = weights * carry_ret
strategy_ret = contributions.sum(axis=1)
strategy_ret.name = "carry_strategy"

ann_return = strategy_ret.mean() * 12
ann_vol = strategy_ret.std() * (12 ** 0.5)
sharpe = ann_return / ann_vol

cum = (1 + strategy_ret).cumprod()
peak = cum.cummax()
drawdown = cum / peak - 1
max_drawdown = drawdown.min()

skewness = strategy_ret.skew()

print(f"Annualized return: {ann_return:.2%}")
print(f"Annualized volatility: {ann_vol:.2%}")
print(f"Sharpe ratio: {sharpe:.2f}")
print(f"Max drawdown: {max_drawdown:.2%}")
print(f"Skewness: {skewness:.2f}")

strategy_ret.to_csv("data/processed/strategy_returns.csv")
weights.to_csv("data/processed/strategy_weights.csv")

fig, (ax1, ax2) = plt.subplots(2, 1, sharex=True, figsize=(10, 7), height_ratios=[2, 1])

ax1.plot(cum)
ax1.axhline(1, color="black", linewidth=0.8)
ax1.set_title("G10 carry strategy: long top 3, short bottom 3 (base 1)")

ax2.fill_between(drawdown.index, drawdown, 0, color="red", alpha=0.4)
ax2.set_title("Drawdown")

plt.tight_layout()
plt.savefig("figures/carry_strategy.png", dpi=150)
plt.show()