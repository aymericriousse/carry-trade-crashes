import pandas as pd
import yfinance as yf
import matplotlib.pyplot as plt
pd.set_option("display.max_columns", None)

fx_raw=yf.download(["EURUSD=X","GBPUSD=X","AUDUSD=X","NZDUSD=X","JPY=X","CAD=X","CHF=X","NOK=X","SEK=X"],start="2006-06-01",end="2026-12-01")
fx_close=fx_raw["Close"]
print(fx_close)
print(fx_close.isna().sum())

fx_close.to_csv("data/raw/fx_daily.csv")

fx = fx_close.rename(columns={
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
print(fx)

fx["JPY"]=1/fx["JPY"]
fx["CAD"]=1/fx["CAD"]
fx["CHF"]=1/fx["CHF"]
fx["NOK"]=1/fx["NOK"]
fx["SEK"]=1/fx["SEK"]

print(fx.tail())

fx_monthly=fx.resample("ME").last()
print(fx_monthly)
print(fx_monthly.isna().sum())

fx_monthly.to_csv("data/processed/fx_monthly.csv")

fx_norm=fx_monthly/fx_monthly.iloc[0]
fx_norm.plot()
plt.title("G10 currencies vs USD (base 1 = June 2006)")
plt.legend(title="Currency", loc="upper left", bbox_to_anchor=(1.01, 1))
plt.tight_layout()
plt.savefig("figures/fx_vs_usd_rebased.png")
plt.show()