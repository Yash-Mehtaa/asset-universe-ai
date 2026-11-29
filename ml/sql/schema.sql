-- Names that must stay: every table and column name (src/*.py and sql/*.sql use them). Nothing here is safe to rename.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS assets (
    asset_id    INTEGER PRIMARY KEY,
    symbol      TEXT NOT NULL UNIQUE,
    src_symbol  TEXT NOT NULL,
    asset_type  TEXT NOT NULL CHECK (asset_type IN ('stock','etf','commodity','crypto')),
    name        TEXT
);

CREATE TABLE IF NOT EXISTS daily_prices (
    asset_id    INTEGER NOT NULL REFERENCES assets(asset_id),
    price_date  TEXT NOT NULL,
    open        REAL NOT NULL CHECK (open > 0),
    high        REAL NOT NULL,
    low         REAL NOT NULL,
    close       REAL NOT NULL CHECK (close > 0),
    volume      INTEGER NOT NULL CHECK (volume >= 0),
    PRIMARY KEY (asset_id, price_date),
    CHECK (high >= low)
) WITHOUT ROWID;

CREATE INDEX IF NOT EXISTS idx_prices_date ON daily_prices (price_date);

CREATE TABLE IF NOT EXISTS data_quality_log (
    log_id      INTEGER PRIMARY KEY,
    asset_id    INTEGER REFERENCES assets(asset_id),
    price_date  TEXT,
    check_name  TEXT NOT NULL,
    result      TEXT NOT NULL,
    detail      TEXT
);

CREATE TABLE IF NOT EXISTS features (
    asset_id     INTEGER NOT NULL REFERENCES assets(asset_id),
    price_date   TEXT NOT NULL,
    ret_1d       REAL,
    ret_5d       REAL,
    ret_20d      REAL,
    ma_ratio     REAL,
    vol_20       REAL,
    rsi_14       REAL,
    vol_chg      REAL,
    up_5d        INTEGER,
    PRIMARY KEY (asset_id, price_date),
    FOREIGN KEY (asset_id, price_date) REFERENCES daily_prices (asset_id, price_date)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS model_runs (
    run_id      INTEGER PRIMARY KEY,
    model_name  TEXT NOT NULL,
    fold        TEXT NOT NULL,
    train_start TEXT NOT NULL,
    train_end   TEXT NOT NULL,
    test_start  TEXT NOT NULL,
    test_end    TEXT NOT NULL,
    n_train     INTEGER NOT NULL,
    n_test      INTEGER NOT NULL,
    accuracy    REAL,
    prec        REAL,
    rec         REAL,
    f1          REAL,
    roc_auc     REAL,
    UNIQUE (model_name, fold)
);

CREATE TABLE IF NOT EXISTS predictions (
    run_id      INTEGER NOT NULL REFERENCES model_runs(run_id),
    asset_id    INTEGER NOT NULL,
    price_date  TEXT NOT NULL,
    prob_up     REAL NOT NULL,
    pred_up     INTEGER NOT NULL,
    actual_up   INTEGER NOT NULL,
    PRIMARY KEY (run_id, asset_id, price_date),
    FOREIGN KEY (asset_id, price_date) REFERENCES daily_prices (asset_id, price_date)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS asset_clusters (
    asset_id    INTEGER PRIMARY KEY REFERENCES assets(asset_id),
    ann_vol     REAL NOT NULL,
    max_dd      REAL NOT NULL,
    cluster_id  INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS backtest_results (
    bt_id       INTEGER PRIMARY KEY,
    strategy    TEXT NOT NULL,
    start_date  TEXT NOT NULL,
    end_date    TEXT NOT NULL,
    total_ret   REAL,
    sharpe      REAL,
    max_dd      REAL,
    win_rate    REAL,
    UNIQUE (strategy, start_date, end_date)
);
