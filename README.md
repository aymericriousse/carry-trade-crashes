# Carry trade crashes and speculative positioning

I built this project to answer one question: **can you see an FX carry trade crash coming by looking at how crowded the trade is?**

I use the G10 currencies from July 2006 to January 2026. Everything is in Python (pandas, numpy, statsmodels, matplotlib), with free public data.

Short answer: crowding tells you when the risk is building up, but not when the crash will happen. A simple filter on the VIX reduces the worst losses, but none of the rules I tested beats the plain strategy in both halves of the sample.

## The idea in a few lines

The carry trade means borrowing in a currency with low interest rates (the yen, for example) and investing in a currency with high rates (the Australian or New Zealand dollar). You earn the interest rate gap every month, as long as exchange rates don't move against you.

Most of the time it works. Then every few years it collapses: when markets panic, everyone closes the same trade at the same time, the yen jumps, the high-yield currencies fall, and months of gains disappear in a few weeks. Traders say carry goes "up the stairs and down the elevator". It happened in 2008, in 2015, in 2020 and again in August 2024.

My hypothesis was that crashes are more violent when too many speculators hold the same position. The CFTC (the US futures regulator) publishes speculators' positions on currency futures every week, so this can be measured.

## What I did, step by step

### 1. Exchange rates (`src/fx_data.py`)

Daily closes for the 9 G10 currencies against the dollar, from Yahoo Finance. Some pairs are quoted as "yen per dollar" and others as "dollars per euro", so I inverted JPY, CAD, CHF, NOK and SEK to have every series in dollars per unit of currency. Then I kept the last price of each month.

![G10 currencies vs USD](figures/fx_vs_usd_rebased.png)

All curves start at 1 in June 2006. You can already see the 2008 crash: AUD, NZD, NOK and SEK lose 20 to 30% in a few months while the yen gains about 25%. You can also see the Swiss franc rising almost all the time (it is the classic safe haven), the yen falling after 2013 and in 2022, the krone dropping with oil in 2014, and the pound after the Brexit vote.

### 2. Interest rates (`src/rates_data.py`)

3-month interbank rates for the 10 countries (OECD data from FRED). FRED blocks requests from Python, so I downloaded the 10 files by hand.

![G10 3-month rates](figures/rates_monthly.png)

In 2007 the New Zealand rate is close to 9% and the Japanese rate below 1%: that gap is what made the yen carry so popular. Rates collapse everywhere in late 2008. Between 2015 and 2022, the Swiss, euro and Swedish rates are negative. In 2022-2023 every central bank hikes to fight inflation, except the Bank of Japan, which only starts in 2024.

### 3. Carry return of each currency (`src/carry_returns.py`)

For each currency and each month, the return of being long that currency, financed in dollars:

```
carry return = change in the exchange rate + (foreign rate - US rate) / 12
```

The rates are taken from the previous month. The return of July uses the rates known at the end of June, otherwise the strategy would use information it didn't have yet.

![Cumulative carry return by currency](figures/carry_returns.png)

This chart shows what 1 dollar invested in each currency would have become. NZD and AUD (high rates) end above 1, the yen (lowest rate) ends around 0.55. In theory, a high-rate currency should lose value by exactly its rate advantage, so carry should earn nothing. In practice it doesn't, and that is why carry trades exist. Since 2014 almost every curve goes down because the dollar got stronger, so the strategy has to be long some currencies and short others to cancel the dollar effect.

### 4. The strategy (`src/carry_strategy.py`)

Every month I rank the 9 currencies by interest rate, buy the 3 highest and sell the 3 lowest, one third each. Buying and selling the same amount makes the portfolio neutral to the dollar.

| Annual return | Volatility | Sharpe ratio | Worst drawdown | Skewness |
|---|---|---|---|---|
| 2.05% | 7.30% | 0.28 | -27.3% | -0.72 |

Before transaction costs, July 2006 to January 2026.

![Carry strategy](figures/carry_strategy.png)

The strategy makes money over 20 years, but not much, and it loses more than a quarter of its value in 2008. It needs until the end of 2012 to get back to its previous high. The negative skewness is the signature of carry: lots of small gains and a few big losses. The red area at the bottom is the drawdown, the loss from the last peak.

### 5. The crashes (`src/crash_analysis.py`)

I kept every episode where the strategy lost more than 10% from its peak. There are three:

| Episode | Peak | Bottom | Loss | Back to the peak |
|---|---|---|---|---|
| Financial crisis | June 2007 | January 2009 | -27.3% | December 2012 |
| Taper tantrum and commodity slump | April 2013 | September 2015 | -13.6% | November 2016 |
| Slow decline, then Covid | February 2017 | March 2020 | -11.0% | September 2023 |

Then I split each loss by currency, to see which positions cost money.

![Contribution by currency during the drawdowns](figures/crash_contributions.png)

This surprised me. Only 2008 is the textbook carry crash, with losses on both sides: the currencies we bought (NZD, NOK, AUD) fell and the yen we sold went up. In 2013-2015 and 2017-2020 the yen has almost nothing to do with it. The losses come from the currencies we bought, mostly NOK and AUD, which fell with oil and commodity prices. In 2017-2020 the strategy wasn't even short the yen: with negative rates, the Swiss franc, the euro and the krona were the cheapest currencies to borrow.

August 2024 barely shows on the monthly chart, so I rebuilt it with daily data:

![August 2024, day by day](figures/august_2024_zoom.png)

The yen starts rising in mid-July. The Bank of Japan raises rates on 31 July (grey line). On 5 August (red line) the Tokyo stock market falls about 12%, the strategy loses 1.8% in one day and the VIX jumps to about 38. In total the strategy loses around 7% between early July and early August, and recovers part of it before the end of the month. Monthly data hides a lot of the violence of this kind of event.

### 6. Measuring crowding (`src/cot_data.py`)

The CFTC reports, every week, how many futures contracts speculators hold long and short on each currency. Futures exist for 7 of my 9 currencies (not NOK and SEK).

For each currency I compute the net position (longs minus shorts, divided by all open contracts), then compare it with its own average over the previous 3 years using a z-score. A z-score of 0 means a normal position, +2 or -2 means a very unusual one. Comparing with each market's own history matters: speculators can be short the yen for years simply because the carry pays, what matters is when they are much more short than usual.

The crowding index averages these z-scores, with a + sign when speculators are on the same side as the strategy. A high value means the carry trade is unusually crowded.

Two details that matter: the report shows Tuesday positions but is published on Friday, so I only use a report once it is public. And I download data from 2003, because the 3-year z-score needs history before the study starts in 2006.

![Carry crowding index](figures/crowding_index.png)

The red areas are the three crashes. Crowding is very high in 2006-2007 before the 2008 crash, around 1 in 2012-2013, about 0.7 at the end of 2016, and it hits its record (about 2) in mid-2024, just before the August crash. It drops to around -1 during each crash, when speculators close their positions. But it is also high in 2021 and 2022 with no crash afterwards.

For the yen alone, the z-score is -2.6 in April 2024 (speculators extremely short yen) and +4.6 in September 2024 after everyone covered.

### 7. Does crowding predict anything? (`src/signal_test.py`)

I tested whether crowding at the end of a month tells you anything about the strategy's return the next month. I compared it with the VIX, because a new signal is only useful if it says something the VIX doesn't already say.

![Next-month return by crowding level](figures/crowding_quintiles.png)

The months are split into 5 groups, from least crowded (1) to most crowded (5).

- The level of crowding does not predict next month's return. The correlation is 0.02 and the regression coefficient is far from significant (t-stat 0.19).
- The worst months come after the least crowded months, not the most crowded ones: 17% of bad months in group 1 against 10% normally. My explanation is that crowding falls while a crash is already happening (speculators are getting out), and bad months tend to follow each other.
- The VIX does predict bad months (logit regression, z-stat 3.19, p-value 0.001). Crowding adds nothing on top of it.

### 8. Trying to improve the strategy, out of sample (`src/improved_strategy.py`)

I tested four simple rules. Each one stops the strategy for a month when its signal is in its riskiest 20%:

1. crowding is very high
2. crowding fell a lot over the last 3 months (speculators are leaving)
3. the VIX is very high
4. rule 2 or rule 3

To avoid fooling myself, I fixed the rules before seeing any result, chose the thresholds using 2006-2016 only, and then applied them without changes to 2017-2026. The returns include transaction costs (0.05% of the amount traded).

| Period | Rule | Annual return | Sharpe | Worst drawdown | Time invested |
|---|---|---|---|---|---|
| 2006-2016 | Base strategy | 2.7% | 0.32 | -27.4% | 100% |
| | High crowding | 1.3% | 0.16 | -27.2% | 80% |
| | Speculators leaving | 2.0% | 0.29 | -21.0% | 80% |
| | High VIX | 2.4% | 0.37 | -15.6% | 80% |
| | VIX or leaving | 0.9% | 0.15 | -17.2% | 64% |
| 2017-2026 | Base strategy | 1.2% | 0.21 | -11.1% | 100% |
| | High crowding | 1.9% | 0.36 | -9.8% | 86% |
| | Speculators leaving | 0.9% | 0.17 | -11.4% | 74% |
| | High VIX | 0.6% | 0.13 | -9.9% | 83% |
| | VIX or leaving | 0.9% | 0.22 | -7.5% | 62% |

![Rules in and out of sample](figures/improved_strategy.png)

The ranking flips between the two periods. The VIX rule is the best in 2006-2016 (it stayed out during the 2008 crash) and the worst in 2017-2026 (the VIX goes up after the damage is done, so the rule exits late and misses the rebound). The high-crowding rule is the worst in 2006-2016 (it left too early in 2006-2007) and the best in 2017-2026, mostly because it stepped aside before August 2024.

With only nine years of test data, I don't read too much into these Sharpe differences. What holds in both periods is that the VIX filters cut the worst losses, at the cost of a lower return.

## What I take away from it

- Carry pays a small premium, but you pay it back in crashes. Over 20 years the Sharpe ratio is only 0.28.
- Not every carry crash is a yen story. Two of the three big drawdowns came from commodity currencies falling.
- Crowding is a good warning light: it was extreme before 2008 and before August 2024. But it can stay high for a year or more without anything happening, so it doesn't tell you when to get out.
- A rule that looks great on past data can fail on new data. Fixing the rules in advance and testing them on years they never saw is what made this clear.

## Data choices and limits

- Yahoo's AUD/USD series starts on 16 May 2006, so the study starts in June 2006.
- OECD rates for the euro area and the UK stop in January 2026, so the study ends there.
- One missing value (US rate, April 2020) is filled with the March value.
- I use 3-month rates for positions held one month, and the OECD values are monthly averages. It is a common approximation since 1-month rates aren't available for all ten countries.
- Carry returns are computed with interest rate gaps, not with real forward prices.
- Yahoo FX data has a few small errors (some daily closes above the daily high) and no volume, since FX trades over the counter. It doesn't matter at monthly frequency.
- The `cot_reports` package silently reused the 2006 file for 2007 (the 2007 archive has a different file name). I found it by checking the dates of each year and now read the CFTC files directly.
- About 235 months and three big crashes is not a lot. These are tendencies, not proof.
- Steps 4 to 7 are before transaction costs, step 8 includes them.

## Run it yourself

```bash
git clone https://github.com/aymericriousse/carry-trade-crashes.git
cd carry-trade-crashes
python -m venv .venv
.venv\Scripts\activate        # on macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Download the 10 FRED series as CSV into `data/raw/rates/` (keep the series code as file name, for example `IR3TIB01USM156N.csv`), then run the scripts in this order:

```bash
python src/fx_data.py
python src/rates_data.py
python src/carry_returns.py
python src/carry_strategy.py
python src/crash_analysis.py
python src/cot_data.py        # downloads the CFTC data on the first run (about 150 MB, not on GitHub)
python src/signal_test.py
python src/improved_strategy.py
```

```
data/raw/         downloaded data
data/processed/   cleaned monthly data and results
src/              one script per step
figures/          the charts in this README
```

Aymeric Riousse, Master's student in Quantitative Finance at ECE Paris.
