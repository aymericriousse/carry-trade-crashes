import pandas as pd
import matplotlib.pyplot as plt

fx=pd.read_csv("data/processed/fx_monthly.csv",index_col=0,parse_dates=True)
rates=pd.read_csv("data/processed/rates_monthly.csv",index_col=0,parse_dates=True)

fx=fx.loc["2006-06-30":"2026-01-31"]

fx_ret=fx.pct_change()
rates_diff=rates.drop(columns="USD").sub(rates["USD"],axis=0)/100/12
rates_diff=rates_diff.shift(1)
carry_ret=fx_ret+rates_diff

carry_ret=carry_ret.dropna()
print(carry_ret.head())
print(carry_ret.isna().sum())

carry_ret.to_csv("data/processed/carry_returns.csv")

(1 + carry_ret).cumprod().plot()
plt.axhline(1,color="black",linewidth=0.8)
plt.title("Cumulative carry return by currency (long vs USD, base 1)")
plt.legend(title="Currency", loc="upper left",bbox_to_anchor=(1.01, 1))
plt.xlabel("")
plt.tight_layout()
plt.savefig("figures/carry_returns.png")
plt.show()