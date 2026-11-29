# SQL price history and ML signals

CS 210 project work for Asset Universe. This folder is separate from the app code in app/ and uses its own SQLite file.

Individual project by Yash Mehta (Net ID ym604).

## What is in here

* sql/schema.sql: all tables, keys, checks and indexes
* sql/features.sql: builds the features table with SQL window functions
* sql/views.sql: three views (asset summary, model scoreboard, accuracy per asset)
* sql/queries.sql: ten example queries (window functions, joins, aggregation)
* src/load.py: reads the raw price files, cleans and checks them, loads SQLite
* src/features.py: runs sql/features.sql
* src/model.py: walk forward training of four models, writes model_runs and predictions
* src/cluster.py: K Means on volatility and drawdown, writes asset_clusters
* src/run_queries.py: runs sql/queries.sql and saves results/query_outputs.txt
* src/eda.py: makes the five charts in figures/
* src/bench.py: index timing test, saves results/index_benchmark.txt
* figures: the five charts
* results: saved outputs

## How to run (about 30 seconds total)

First put the 19 raw price files in ml/data/raw (see the Data section). The database asset_universe.db is built by the scripts and is not stored in git.

pip install -r requirements.txt
python src/load.py
python src/features.py
python src/model.py
python src/cluster.py
python src/run_queries.py
python src/eda.py
python src/bench.py

## Data

Daily prices for 19 stocks and ETFs from 2012-11-12 to 2017-11-10 (1,260 trading days each).
Source: the Kaggle "Huge Stock Market Dataset" by Boris Marjanovic, read from a public GitHub copy (masaok/kaggle-boris-huge-stock-market-dataset).
META is stored under its old ticker FB in the source files.
Crypto and live data from the APIs are not loaded yet.

The raw files are not stored in this repo. To rebuild, download the dataset and copy these 19 files into ml/data/raw: aapl, amzn, dia, fb, gld, googl, iwm, jpm, msft, nvda, qqq, slv, spy, tsla, uso, v, voo, vti, wmt (each named like aapl.us.txt, taken from the Stocks and ETFs folders).
