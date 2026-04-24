# NASDAQ Share-Price Dataset — Data Card

> A small, reproducible dataset of daily share prices for five NASDAQ Big-Tech
> companies, collected from Yahoo Finance. Intended as a training / benchmark
> dataset for time-series and data-quality exercises.

| Field | Value |
|---|---|
| **Maintainer** | Amelia Bielaszewska |
| **Course** | Assignment on Data-Quality KPIs for AI training data |
| **Collection date** | 2026-04-23 (last observation in every ticker) |
| **License** | Data © Yahoo. Personal / educational use only. Code: MIT. |
| **Primary task** | Univariate time-series forecasting, data-quality analysis |
| **File format** | CSV (one file per ticker), UTF-8, comma-separated |
| **Total rows** | 1 127 (62 + 124 + 189 + 251 + 501) |

---

## 1. Source of Data — full description

All price data is pulled from **Yahoo Finance**
([https://finance.yahoo.com](https://finance.yahoo.com)) through the
open-source Python package
[`yfinance`](https://github.com/ranaroussi/yfinance).

Yahoo Finance aggregates official end-of-day OHLCV (Open, High, Low, Close,
Volume) data from the listing exchange — NASDAQ in our case. The figures are
**auto-adjusted for splits and dividends** (`auto_adjust=True`), so the Close
price is directly comparable across time.

### 1.1 Companies and look-back windows

Each ticker was downloaded with a **different look-back window on purpose**, as
required by the brief. The actual periods collected by this run:

| # | Company              | Ticker  | Exchange | Requested | First date | Last date  | Rows |
|---|----------------------|---------|----------|-----------|------------|------------|------|
| 1 | Apple Inc.           | `AAPL`  | NASDAQ   | 3 months  | 2026-01-26 | 2026-04-23 |   62 |
| 2 | Microsoft Corp.      | `MSFT`  | NASDAQ   | 6 months  | 2025-10-24 | 2026-04-23 |  124 |
| 3 | Alphabet Inc.        | `GOOGL` | NASDAQ   | 9 months  | 2025-07-24 | 2026-04-23 |  189 |
| 4 | Amazon.com Inc.      | `AMZN`  | NASDAQ   | 1 year    | 2025-04-24 | 2026-04-23 |  251 |
| 5 | NVIDIA Corp.         | `NVDA`  | NASDAQ   | 2 years   | 2024-04-24 | 2026-04-23 |  501 |

### 1.2 Schema (columns in every per-ticker CSV)

| Column             | Type                | Description |
|--------------------|---------------------|-------------|
| `Date`             | `datetime` (index)  | Trading day, US/Eastern close |
| `Open`             | `float`             | Adjusted opening price (USD) |
| `High`             | `float`             | Adjusted intra-day high (USD) |
| `Low`              | `float`             | Adjusted intra-day low (USD) |
| `Close`            | `float`             | Adjusted closing price (USD) |
| `Volume`           | `int`               | Shares traded on that day |
| `Ticker`           | `str`               | Ticker symbol |
| `RequestedPeriod`  | `str`               | yfinance period string (`3mo`, `6mo`, `9mo`, `1y`, `2y`) |

### 1.3 How to reproduce

```bash
pip install yfinance pandas numpy matplotlib seaborn
jupyter notebook NASDAQ_DataCard_Analysis.ipynb
# Run All
```

Artifacts produced by the notebook:
- `data/AAPL.csv`, `data/MSFT.csv`, `data/GOOGL.csv`, `data/AMZN.csv`, `data/NVDA.csv`
- `kpi_report.json` — machine-readable KPI summary

### 1.4 Descriptive statistics (Close price, this run)

| Ticker | Mean Close | Std   | Min    | Max    | Avg daily return | Volatility |
|--------|-----------:|------:|-------:|-------:|-----------------:|-----------:|
| AAPL   |     261.54 |  8.31 | 246.63 | 277.86 |           +0.127 %|    1.640 % |
| MSFT   |     443.69 | 48.92 | 356.77 | 539.83 |           −0.167 %|    1.838 % |
| GOOGL  |     280.79 | 44.80 | 188.70 | 343.45 |           +0.319 %|    1.796 % |
| AMZN   |     222.09 | 14.72 | 184.42 | 255.36 |           +0.144 %|    1.936 % |
| NVDA   |     147.69 | 31.71 |  79.63 | 207.02 |           +0.231 %|    3.059 % |

NVDA is the most volatile — expected, given its exposure to the AI / GPU cycle
over the 2-year window. MSFT is the only name with a negative average daily
return over the 6-month window.

---

## 2. Data-Quality KPIs

All KPIs are reported on a `[0, 1]` scale (higher = better). Values below come
from the actual run of `NASDAQ_DataCard_Analysis.ipynb` on **2026-04-24**.

### 2.1 Completeness — **0.98**

> *Share of expected trading days actually present in the downloaded window.*

Formula: `score = 0.5 · day_coverage + 0.5 · cell_coverage`, where
`day_coverage = |actual ∩ expected| / |expected|` using `pandas`' US
business-day calendar, and `cell_coverage = 1 − NaN_cells / total_cells`.

**Result:** 0.98 for every ticker. The 2 % gap from 1.00 is explained by US
market holidays inside each window (Memorial Day, Independence Day, etc.),
which the pure business-day calendar treats as "expected" but which are in
reality days the exchange is closed. This is **not** data loss — it is a
calendar artefact, and does not require cleaning before training.

### 2.2 Latency — **0.80**

> *Freshness of the most recent observation.*

Formula: `score = max(0, 1 − age_days / 5)`, `age_days = today − last_obs`.

**Result:** 0.80 for every ticker. The last observation is **2026-04-23**
(Thursday close), the notebook was run on **2026-04-24** (Friday morning,
before the US market closed). Age = 1 business day → score = 1 − 1/5 = 0.80.
This is the normal operating regime for a Yahoo-Finance-based pipeline; the
EOD file for Friday would lift this KPI to 1.00 after the US close.

### 2.3 Accuracy — **1.00**

> *Internal consistency of OHLC values.*

For every row the following relations must hold:

- `High ≥ max(Open, Close, Low)`
- `Low  ≤ min(Open, Close, High)`
- `Volume ≥ 0`
- `Close > 0`

Formula: `score = valid_rows / total_rows`.

**Result:** 1.00 for every ticker — 0 bad rows out of 1 127. The exchange feed
enforces these invariants upstream and yfinance passes them through unchanged.

### 2.4 Consistency — **0.50**  *(finding — see below)*

> *Structural regularity of the dataset.*

Four checks, each worth 0.25:

1. No duplicated timestamps.
2. Index monotonically increasing.
3. All OHLCV columns have a numeric dtype.
4. Schema (column set) is identical across tickers.

**Result:** 0.50 for every ticker. Checks (1) and (2) pass; checks (3) and
(4) fail.

**Root cause (finding).** When `yfinance.download()` is called for a single
ticker in recent versions it returns a DataFrame with a **`MultiIndex` on the
columns** (level 0 = price field, level 1 = ticker symbol). Consequently:

- `REFERENCE_COLS = {"Open", "High", "Low", "Close", "Volume"}` is not a
  subset of the flat column list (`schema_ok` = False).
- `df["Open"]` returns a one-column DataFrame rather than a Series, which the
  `is_numeric_dtype` check flags as non-numeric (`dtypes_ok` = False).

This is a **genuine structural weakness** of the raw feed that would confuse
any downstream consumer that expects a flat schema — including most
training pipelines.

**Remediation (one-liner).** Flatten the columns immediately after download:

```python
df.columns = df.columns.get_level_values(0)
```

After this fix, Consistency rises to 1.00 and the aggregate data-quality
score reaches 0.945.

### 2.5 KPI dashboard

| Ticker | Completeness | Latency | Accuracy | Consistency | **Overall** |
|--------|:---:|:---:|:---:|:---:|:---:|
| AAPL   | 0.98 | 0.80 | 1.00 | 0.50 | **0.82** |
| MSFT   | 0.98 | 0.80 | 1.00 | 0.50 | **0.82** |
| GOOGL  | 0.98 | 0.80 | 1.00 | 0.50 | **0.82** |
| AMZN   | 0.98 | 0.80 | 1.00 | 0.50 | **0.82** |
| NVDA   | 0.98 | 0.80 | 1.00 | 0.50 | **0.82** |

The score is identical across tickers because every root-cause affects every
ticker in the same way (same calendar, same collection time, same yfinance
response shape).

---

## 3. Conclusion

### 3.1 What the numbers say

The Yahoo Finance NASDAQ dataset, **as delivered by the raw yfinance call**,
scores **0.82 / 1.00** overall. The breakdown shows that:

- **Accuracy** is perfect — OHLC invariants hold for every row.
- **Completeness** is effectively perfect (0.98) — the 0.02 penalty comes
  from treating US market holidays as expected trading days; it is not
  actual data loss.
- **Latency** is the operating-regime baseline (0.80). A re-run after the US
  close would trivially push this to 1.00.
- **Consistency** is the real weakness (0.50). It stems from a single
  structural choice made by yfinance (`MultiIndex` columns) and is fixed by
  one line of code.

### 3.2 Fitness for AI training

For models that need price history — baseline forecasting, volatility
estimation, pair-trading experiments, or intro-level reinforcement learning —
the dataset is **training-ready after a one-line column flattening**. Without
that flattening, any code that references columns by name (`df["Close"]`,
`df.filter(regex=...)`) will silently return objects of the wrong shape and
introduce hard-to-trace bugs downstream.

For production applications additional concerns apply:

- **Look-ahead bias**: adjusted prices change retroactively when a new split
  or dividend is declared. Always snapshot the dataset with a fixed
  `generated_at_utc` (see `kpi_report.json`) before training.
- **Survivorship bias**: only current NASDAQ components are included;
  delisted tickers are absent.
- **Coverage**: 5 tickers × 1 127 rows is enough for teaching; serious work
  needs broader coverage (the full NASDAQ-100 or NASDAQ-Composite).

### 3.3 Next steps

1. Apply the MultiIndex-flattening fix in the download function and rerun —
   target overall KPI ≥ 0.95.
2. Extend to the full NASDAQ-100 with the same KPI pipeline.
3. Add intraday data (1-minute or 5-minute bars) to raise granularity.
4. Automate the nightly re-run and publish KPI scores as a GitHub Actions
   badge on the repo.

---

## 4. Repository layout

```
.
├── NASDAQ_DataCard_Analysis.ipynb   ← main notebook (with outputs)
├── README.md                        ← this data card
├── data/
│   ├── AAPL.csv
│   ├── MSFT.csv
│   ├── GOOGL.csv
│   ├── AMZN.csv
│   └── NVDA.csv
└── kpi_report.json                  ← generated by the notebook
```

---

## 5. Citation

If you use this dataset, please cite it as:

```
Bielaszewska A. (2026). NASDAQ Share-Price Dataset with Data-Quality KPIs.
GitHub repository. https://github.com/<your-username>/nasdaq-datacard
```

Data © Yahoo Finance. Accessed through `yfinance` under its Apache-2.0 license.
