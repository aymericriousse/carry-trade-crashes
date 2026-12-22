import pandas as pd
import yfinance as yf
import matplotlib.pyplot as plt

strategy_returns=pd.read_csv("data/processed/strategy_returns.csv",index_col=0,parse_dates=True)
strategy_ret = strategy_returns["carry_strategy"]
worst_months = strategy_ret.nsmallest(10)
print(worst_months)
strategy_weights=pd.read_csv("data/processed/strategy_weights.csv",index_col=0,parse_dates=True)
carry_returns=pd.read_csv("data/processed/carry_returns.csv",index_col=0,parse_dates=True)


cum = (1 + strategy_ret).cumprod()
peak = cum.cummax()
drawdown = cum / peak - 1

episode_id = (drawdown == 0).cumsum()
episodes = drawdown.groupby(episode_id).agg(["min", "idxmin"])
print(episodes)

dates = drawdown.index.to_series().groupby(episode_id).agg(["first", "last"])
episodes = episodes.join(dates)

big_episodes = episodes[episodes["min"] < -0.10]
print(big_episodes)
big_episodes.to_csv("data/processed/crash_episodes.csv")

contributions = strategy_weights * carry_returns

crash_contribs = {}
for episode, row in big_episodes.iterrows():
    start = row["first"]
    trough = row["idxmin"]
    contrib = contributions.loc[start:trough].iloc[1:].sum()
    label = f"{start:%Y-%m} to {trough:%Y-%m}"
    crash_contribs[label] = contrib

crash_contribs = pd.DataFrame(crash_contribs)
print(crash_contribs.round(3))
crash_contribs.to_csv("data/processed/crash_contributions.csv")

crash_contribs.plot(kind="bar")
plt.axhline(0, color="black", linewidth=0.8)
plt.title("Contribution by currency during the 3 largest drawdowns")
plt.legend(title="Episode")
plt.xlabel("")
plt.tight_layout()
plt.savefig("figures/crash_contributions.png", dpi=150)
plt.show()

fx_daily = pd.read_csv("data/raw/fx_daily.csv", index_col=0, parse_dates=True)
fx_daily = fx_daily.rename(columns={
    "EURUSD=X": "EUR",
    "GBPUSD=X": "GBP",
    "AUDUSD=X": "AUD",
    "NZDUSD=X": "NZD",
    "JPY=X": "JPY",
    "CAD=X": "CAD",
    "CHF=X": "CHF",
    "NOK=X": "NOK",
    "SEK=X": "SEK",
})
fx_daily["JPY"] = 1 / fx_daily["JPY"]
fx_daily["CAD"] = 1 / fx_daily["CAD"]
fx_daily["CHF"] = 1 / fx_daily["CHF"]
fx_daily["NOK"] = 1 / fx_daily["NOK"]
fx_daily["SEK"] = 1 / fx_daily["SEK"]

fx_daily = fx_daily.loc["2024-06-01":"2024-09-30"].ffill()

daily_ret = fx_daily.pct_change().iloc[1:]
daily_weights = strategy_weights.reindex(daily_ret.index, method="bfill")
daily_strat = (daily_weights * daily_ret).sum(axis=1)
daily_cum = (1 + daily_strat).cumprod()
print(daily_strat.nsmallest(5))

vix = yf.download("^VIX", start="2024-06-01", end="2024-10-01")["Close"]["^VIX"]
usdjpy = 1 / fx_daily["JPY"]

fig, (ax1, ax2, ax3) = plt.subplots(3, 1, sharex=True, figsize=(10, 8))

ax1.plot(daily_cum)
ax1.set_title("Carry strategy, daily (base 1 = June 2024)")

ax2.plot(usdjpy)
ax2.set_title("USD/JPY (down = yen stronger)")

ax3.plot(vix)
ax3.set_title("VIX")

for ax in (ax1, ax2, ax3):
    ax.axvline(pd.Timestamp("2024-07-31"), color="grey", linestyle="--", linewidth=0.8)
    ax.axvline(pd.Timestamp("2024-08-05"), color="red", linestyle="--", linewidth=0.8)

plt.tight_layout()
plt.savefig("figures/august_2024_zoom.png", dpi=150)
plt.show()