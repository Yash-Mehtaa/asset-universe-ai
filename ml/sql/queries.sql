-- Names that must stay: every table, view and column name. Query order must stay (src/run_queries.py numbers them Q1, Q2 and so on and the report refers to those numbers).

SELECT a.symbol, a.asset_type, COUNT(*) AS n_days, MIN(p.price_date) AS first_date, MAX(p.price_date) AS last_date
FROM daily_prices p JOIN assets a USING (asset_id)
GROUP BY a.asset_id
ORDER BY a.asset_type, a.symbol;

SELECT asset_type, symbol, price_date, ROUND(ret_20d, 4) AS best_20d_return
FROM (
    SELECT a.asset_type, a.symbol, f.price_date, f.ret_20d,
           RANK() OVER (PARTITION BY a.asset_type ORDER BY f.ret_20d DESC) AS rk
    FROM features f JOIN assets a USING (asset_id)
)
WHERE rk = 1;

SELECT a.asset_type, ROUND(AVG(f.up_5d), 4) AS share_up, ROUND(AVG(f.rel_up_5d), 4) AS share_above_median, COUNT(*) AS n_rows
FROM features f JOIN assets a USING (asset_id)
WHERE f.up_5d IS NOT NULL
GROUP BY a.asset_type;

SELECT * FROM v_asset_summary ORDER BY max_drawdown;

SELECT check_name, action, COUNT(*) AS n_assets, SUM(n_rows) AS n_rows
FROM data_quality_log
GROUP BY check_name, action
ORDER BY check_name, action;

SELECT c.cluster_id, GROUP_CONCAT(a.symbol, ' ') AS members, ROUND(AVG(c.ann_vol), 3) AS avg_ann_vol, ROUND(AVG(c.max_dd), 3) AS avg_max_dd
FROM asset_clusters c JOIN assets a USING (asset_id)
GROUP BY c.cluster_id
ORDER BY avg_ann_vol;

SELECT * FROM v_model_scoreboard ORDER BY task, feature_set, auc_rank;

SELECT fold, model_name, ROUND(roc_auc, 4) AS roc_auc, RANK() OVER (PARTITION BY fold ORDER BY roc_auc DESC) AS rk
FROM model_runs
WHERE task = 'up_5d' AND feature_set = 'all' AND model_name != 'ml_signal'
ORDER BY fold, rk;

SELECT m.task, p.pred_up, p.actual_up, COUNT(*) AS n
FROM predictions p JOIN model_runs m USING (run_id)
WHERE m.model_name = 'ml_signal'
GROUP BY m.task, p.pred_up, p.actual_up
ORDER BY m.task, p.pred_up, p.actual_up;

SELECT a.name, ROUND(b.total_ret, 3) AS total_ret, ROUND(b.ann_ret, 3) AS ann_ret, ROUND(b.sharpe, 3) AS sharpe,
       ROUND(b.max_dd, 3) AS max_dd, ROUND(b.win_rate, 3) AS win_rate, b.n_trades,
       RANK() OVER (ORDER BY b.sharpe DESC) AS sharpe_rank
FROM backtest_results b JOIN agents a USING (agent_id)
WHERE a.variant = 'base' AND a.reviewed = 0
ORDER BY sharpe_rank;

SELECT ROUND(p.prob_up, 1) AS prob_bucket, COUNT(*) AS n_buys, ROUND(AVG(f.fwd_ret_5d), 4) AS avg_fwd_5d_return
FROM trades t
JOIN agents a USING (agent_id)
JOIN predictions p ON p.run_id = t.run_id AND p.asset_id = t.asset_id AND p.price_date = t.signal_date
JOIN features f ON f.asset_id = t.asset_id AND f.price_date = t.signal_date
WHERE a.name = 'ml_signal' AND t.side = 'buy' AND f.fwd_ret_5d IS NOT NULL
GROUP BY prob_bucket
ORDER BY prob_bucket;

SELECT name, action, COUNT(*) AS n_reviews, ROUND(AVG(avg_after - avg_before) * 10000, 2) AS change_in_daily_return_bps
FROM v_review_effect
WHERE n_after = 63
GROUP BY name, action
ORDER BY name, action;

SELECT name, changed_on, ended_on, triggered_by, params, ann_ret, version_rank
FROM v_version_perf
WHERE name = 'ml_signal_reviewed' AND version_rank <= 3
ORDER BY version_rank;

WITH y AS (
    SELECT agent_id, SUBSTR(snap_date, 1, 4) AS yr, MAX(snap_date) AS d FROM performance_snapshots GROUP BY agent_id, SUBSTR(snap_date, 1, 4)
),
v AS (
    SELECT y.agent_id, y.yr, s.total_value FROM y JOIN performance_snapshots s ON s.agent_id = y.agent_id AND s.snap_date = y.d
)
SELECT a.name, v.yr, ROUND(v.total_value / COALESCE(LAG(v.total_value) OVER (PARTITION BY v.agent_id ORDER BY v.yr), 10000.0) - 1, 3) AS year_return
FROM v JOIN agents a USING (agent_id)
WHERE a.name IN ('short_term', 'mid_term', 'long_term', 'ml_signal', 'ml_relative', 'equal_weight', 'buy_hold_spy')
ORDER BY a.name, v.yr;
