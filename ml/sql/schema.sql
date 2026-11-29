-- Names that must stay: every table and column name (the Python files and views read them). Names that can change: index names and the CHECK limits.

PRAGMA foreign_keys = ON;

CREATE TABLE assets (
    asset_id    INTEGER PRIMARY KEY,
    symbol      TEXT NOT NULL UNIQUE,
    src_symbol  TEXT NOT NULL,
    asset_type  TEXT NOT NULL CHECK (asset_type IN ('stock', 'etf', 'commodity', 'crypto')),
    name        TEXT NOT NULL
);

CREATE TABLE daily_prices (
    asset_id    INTEGER NOT NULL REFERENCES assets (asset_id),
    price_date  TEXT NOT NULL,
    open        REAL NOT NULL CHECK (open > 0),
    high        REAL NOT NULL,
    low         REAL NOT NULL,
    close       REAL NOT NULL CHECK (close > 0),
    volume      INTEGER NOT NULL CHECK (volume >= 0),
    PRIMARY KEY (asset_id, price_date),
    CHECK (high >= low)
) WITHOUT ROWID;

CREATE INDEX idx_prices_date ON daily_prices (price_date);

CREATE TABLE data_quality_log (
    log_id      INTEGER PRIMARY KEY,
    asset_id    INTEGER NOT NULL REFERENCES assets (asset_id),
    check_name  TEXT NOT NULL,
    n_rows      INTEGER NOT NULL,
    action      TEXT NOT NULL CHECK (action IN ('none', 'kept', 'dropped', 'fixed')),
    detail      TEXT
);

CREATE TABLE features (
    asset_id     INTEGER NOT NULL,
    price_date   TEXT NOT NULL,
    ret_1d       REAL,
    ret_5d       REAL,
    ret_20d      REAL,
    ret_60d      REAL,
    ma_ratio     REAL,
    vol_20       REAL,
    rsi_14       REAL,
    vol_chg      REAL,
    mkt_ret_5d   REAL,
    rel_ret_20   REAL,
    rank_ret_20  REAL,
    dist_hi_60   REAL,
    fwd_ret_5d   REAL,
    up_5d        INTEGER,
    rel_up_5d    INTEGER,
    PRIMARY KEY (asset_id, price_date),
    FOREIGN KEY (asset_id, price_date) REFERENCES daily_prices (asset_id, price_date)
) WITHOUT ROWID;

CREATE TABLE model_runs (
    run_id       INTEGER PRIMARY KEY,
    task         TEXT NOT NULL CHECK (task IN ('up_5d', 'rel_up_5d')),
    model_name   TEXT NOT NULL,
    feature_set  TEXT NOT NULL CHECK (feature_set IN ('base7', 'all')),
    fold         INTEGER NOT NULL,
    train_start  TEXT NOT NULL,
    train_end    TEXT NOT NULL,
    test_start   TEXT NOT NULL,
    test_end     TEXT NOT NULL,
    n_train      INTEGER NOT NULL,
    n_test       INTEGER NOT NULL,
    params       TEXT,
    cv_auc       REAL,
    accuracy     REAL,
    prec         REAL,
    rec          REAL,
    f1           REAL,
    roc_auc      REAL,
    ic           REAL,
    UNIQUE (task, model_name, feature_set, fold)
);

CREATE TABLE predictions (
    run_id      INTEGER NOT NULL REFERENCES model_runs (run_id),
    asset_id    INTEGER NOT NULL,
    price_date  TEXT NOT NULL,
    prob_up     REAL NOT NULL,
    pred_up     INTEGER NOT NULL,
    actual_up   INTEGER NOT NULL,
    PRIMARY KEY (run_id, asset_id, price_date),
    FOREIGN KEY (asset_id, price_date) REFERENCES daily_prices (asset_id, price_date)
) WITHOUT ROWID;

CREATE TABLE asset_clusters (
    asset_id    INTEGER PRIMARY KEY REFERENCES assets (asset_id),
    ann_vol     REAL NOT NULL,
    max_dd      REAL NOT NULL,
    cluster_id  INTEGER NOT NULL
);

CREATE TABLE agents (
    agent_id          INTEGER PRIMARY KEY,
    name              TEXT NOT NULL UNIQUE,
    role              TEXT NOT NULL CHECK (role IN ('agent', 'benchmark')),
    variant           TEXT NOT NULL CHECK (variant IN ('base', 'lag0', 'weekly', 'nocrypto')),
    exec_lag          INTEGER NOT NULL CHECK (exec_lag IN (0, 1)),
    cadence_days      INTEGER NOT NULL CHECK (cadence_days >= 1),
    reviewed          INTEGER NOT NULL CHECK (reviewed IN (0, 1)),
    starting_capital  REAL NOT NULL CHECK (starting_capital > 0)
);

CREATE TABLE strategies (
    agent_id  INTEGER PRIMARY KEY REFERENCES agents (agent_id),
    template  TEXT NOT NULL,
    params    TEXT NOT NULL,
    version   INTEGER NOT NULL
);

CREATE TABLE decisions (
    decision_id      INTEGER PRIMARY KEY,
    agent_id         INTEGER NOT NULL REFERENCES agents (agent_id),
    review_date      TEXT NOT NULL,
    action           TEXT NOT NULL CHECK (action IN ('keep', 'tune')),
    trailing_ret     REAL,
    bench_ret        REAL,
    reasoning        TEXT NOT NULL,
    proposed         TEXT,
    applied          TEXT,
    rejected_reason  TEXT
);

CREATE TABLE strategy_history (
    hist_id      INTEGER PRIMARY KEY,
    agent_id     INTEGER NOT NULL REFERENCES agents (agent_id),
    template     TEXT NOT NULL,
    params       TEXT NOT NULL,
    changed_on   TEXT NOT NULL,
    triggered_by TEXT NOT NULL,
    decision_id  INTEGER REFERENCES decisions (decision_id)
);

CREATE TABLE trades (
    trade_id      INTEGER PRIMARY KEY,
    agent_id      INTEGER NOT NULL REFERENCES agents (agent_id),
    asset_id      INTEGER NOT NULL REFERENCES assets (asset_id),
    signal_date   TEXT NOT NULL,
    trade_date    TEXT NOT NULL,
    side          TEXT NOT NULL CHECK (side IN ('buy', 'sell')),
    quantity      REAL NOT NULL CHECK (quantity > 0),
    price         REAL NOT NULL CHECK (price > 0),
    notional      REAL NOT NULL,
    realized_pnl  REAL,
    rationale     TEXT,
    run_id        INTEGER REFERENCES model_runs (run_id)
);

CREATE INDEX idx_trades_agent ON trades (agent_id, trade_date);

CREATE TABLE holdings (
    agent_id  INTEGER NOT NULL REFERENCES agents (agent_id),
    asset_id  INTEGER NOT NULL REFERENCES assets (asset_id),
    quantity  REAL NOT NULL,
    avg_cost  REAL NOT NULL,
    PRIMARY KEY (agent_id, asset_id)
) WITHOUT ROWID;

CREATE TABLE performance_snapshots (
    agent_id        INTEGER NOT NULL REFERENCES agents (agent_id),
    snap_date       TEXT NOT NULL,
    cash            REAL NOT NULL,
    holdings_value  REAL NOT NULL,
    total_value     REAL NOT NULL,
    pnl_pct         REAL NOT NULL,
    PRIMARY KEY (agent_id, snap_date)
) WITHOUT ROWID;

CREATE TABLE backtest_results (
    bt_id       INTEGER PRIMARY KEY,
    agent_id    INTEGER NOT NULL UNIQUE REFERENCES agents (agent_id),
    start_date  TEXT NOT NULL,
    end_date    TEXT NOT NULL,
    n_days      INTEGER NOT NULL,
    total_ret   REAL NOT NULL,
    ann_ret     REAL NOT NULL,
    sharpe      REAL,
    max_dd      REAL NOT NULL,
    win_rate    REAL,
    n_trades    INTEGER NOT NULL,
    turnover    REAL
);
