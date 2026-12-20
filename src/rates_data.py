import pandas as pd
import matplotlib.pyplot as plt
pd.set_option("display.max_columns", None)

series = {
    "USD": "IR3TIB01USM156N",
    "EUR": "IR3TIB01EZM156N",
    "GBP": "IR3TIB01GBM156N",
    "JPY": "IR3TIB01JPM156N",
    "CHF": "IR3TIB01CHM156N",
    "AUD": "IR3TIB01AUM156N",
    "NZD": "IR3TIB01NZM156N",
    "CAD": "IR3TIB01CAM156N",
    "NOK": "IR3TIB01NOM156N",
    "SEK": "IR3TIB01SEM156N",
}

rates_list = []
for currency, code in series.items():
    rate = pd.read_csv("data/raw/rates/" + code + ".csv", index_col="observation_date", parse_dates=True)
    rate=rate.rename(columns={code: currency})
    rates_list.append(rate)
rates = pd.concat(rates_list, axis=1, sort=True)
print(rates)

for currency in rates.columns:
    print(currency, rates[currency].last_valid_index())

rates_monthly=rates.loc["2006-06-01":"2026-01-01"]
rates_monthly=rates_monthly.resample("ME").last()
rates_monthly = rates_monthly.ffill()
print(rates_monthly)
print(rates_monthly.isna().sum())
rates_monthly.to_csv("data/processed/rates_monthly.csv")

rates_monthly.plot()
plt.axhline(0, color="black", linewidth=0.8)
plt.title("G10 3-month interbank rates (%)")
plt.legend(title="Currency", loc="upper left", bbox_to_anchor=(1.01, 1))
plt.xlabel("")
plt.tight_layout()
plt.savefig("figures/rates_monthly.png")
plt.show()
