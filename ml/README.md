# Asset Universe: A SQL Backed AI Investment Simulator with ML Trading Signals (final submission)

CS 210 Data Management in Data Science. Individual project by Yash Mehta (Net ID ym604).

## What is in here

* sql/schema.sql: all 15 tables, keys, CHECK rules and the date index
* sql/features.sql: builds the features table with SQL window functions
* sql/views.sql: 8 views (asset summary, model scoreboard, accuracy per asset, agent daily and performance metrics, 2010 to 2013 and 2014 to 2017 split performance, version performance, review effect)
* sql/queries.sql: 14 example queries (window functions, joins, subqueries, aggregation)
* src/load.py: reads the raw price files, runs 9 cleaning checks, loads SQLite
* src/features.py: runs sql/features.sql
* src/model.py: walk forward training and tuning of the models (8 test years, 2 tasks), writes model_runs and predictions
* src/sim.py: runs the 29 backtest agents, writes trades, holdings, decisions, strategy_history, performance_snapshots and backtest_results
* src/strategies and src/risk.py: the strategy classes and risk layer (copied from my app, plus ml_signal, ml_wide, ml_tilt and equal_weight)
* src/cluster.py: K Means on volatility and drawdown, writes asset_clusters
* src/stats.py: block bootstrap intervals (results/model_ci.csv, results/strategy_ci.csv)
* src/tune.py: scores the 13 ML strategy settings on 2010 to 2013 and 2014 to 2017 and marks the best 2010 to 2013 setting (results/tuning.csv)
* src/checks.py: 7 correctness tests (results/checks.txt)
* src/run_queries.py: runs sql/queries.sql and saves results/query_outputs.txt
* src/eda.py: makes the six charts in figures/
* src/schema_diagram.py: draws the table diagram (figures/er_diagram.png) from the database
* src/bench.py: index timing test (results/index_benchmark.txt)
* src/run_all.py: runs everything above in order
* asset_universe.db: the finished SQLite database
* data/raw: the 21 raw price files and the crypto data license
* results: saved outputs

## How to run

Needs Python 3 and SQLite 3.35 or newer (for SQRT and POWER in SQL). The whole pipeline takes about 9 minutes on 2 CPUs, and almost all of that is model.py.

    pip install -r requirements.txt
    python src/run_all.py

This deletes and rebuilds asset_universe.db, and rewrites results/ and figures/. To run one step at a time, use the order in src/run_all.py: load.py, features.py, model.py, sim.py, cluster.py, stats.py, tune.py, checks.py, run_queries.py, eda.py, schema_diagram.py, bench.py. Every script runs from any folder. Fixed random seeds are used, so the results should match the report. The only numbers that change from computer to computer are the two index timings from bench.py.

## Data

* Stocks, ETFs and commodity ETFs (19 assets): Kaggle "Huge Stock Market Dataset" by Boris Marjanovic, read from a public GitHub copy.
  Kaggle: https://www.kaggle.com/datasets/borismarjanovic/price-volume-data-for-all-us-stocks-etfs
  GitHub copy: https://github.com/masaok/kaggle-boris-huge-stock-market-dataset
  Files are data/raw/<ticker>.us.txt. META is stored under its old ticker FB (fb.us.txt).
* Crypto (BTC and ETH): "Cryptocurrency Historical Prices" by Jesse Vent (CoinMarketCap scrape, MIT license, see data/raw/CRYPTO_LICENSE.txt).
  Kaggle: https://www.kaggle.com/datasets/jessevent/all-crypto-currencies
  GitHub: https://github.com/JesseVent/Crypto-Market-Scraper
  data/raw/btc.crypto.csv and eth.crypto.csv are the BTC and ETH rows of crypto-markets.csv, saved as Date,Open,High,Low,Close,Volume.
* Window used: 2005-02-25 to 2017-11-06, using SPY's trading days as the calendar (crypto weekend rows are dropped).
* To use other data, put files in data/raw in the same format and edit the asset list at the top of src/load.py.

## Notes

* The "reviewed" agents use a rule based reviewer that stands in for Claude. My app (GitHub repo asset-universe-ai) is set up to call the Claude API for reviews, but the backtest covers 2010 to 2017, which Claude's training data includes, and API runs can't be repeated exactly. So this tests the review pipeline in SQL, not Claude's judgment.
* Backtests have no trading costs, and the asset list is today's well known names, so results are shown with these limits in the report.
