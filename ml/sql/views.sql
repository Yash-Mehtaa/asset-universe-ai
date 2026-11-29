-- Names that must stay: the view names and every table and column name they use. Nothing else here is a free name. Needs SQLite 3.35 or newer for SQRT and POWER.

DROP VIEW IF EXISTS v_asset_summary;
DROP VIEW IF EXISTS v_model_scoreboard;
DROP VIEW IF EXISTS v_asset_accuracy;
DROP VIEW IF EXISTS v_agent_daily;
DROP VIEW IF EXISTS v_agent_perf;
DROP VIEW IF EXISTS v_split_perf;
DROP VIEW IF EXISTS v_version_perf;
DROP VIEW IF EXISTS v_review_effect;

CREATE VIEW v_asset_summary AS
WITH r AS (
    SELECT asset_id, price_date, close,
           close / LAG(close) OVER (PARTITION BY asset_id ORDER BY price_date) - 1 AS r1,
           MAX(close) OVER (PARTITION BY asset_id ORDER BY price_date ROWS UNBOUNDED PRECEDING) AS peak
    FROM daily_prices
)
SELECT a.symbol, a.asset_type,
       MIN(r.price_date) AS first_date, MAX(r.price_date) AS last_date, COUNT(*) AS n_days,
       ROUND(MAX(CASE WHEN r.price_date = (SELECT MAX(price_date) FROM daily_prices WHERE asset_id = r.asset_id) THEN r.close END)
           / MAX(CASE WHEN r.price_date = (SELECT MIN(price_date) FROM daily_prices WHERE asset_id = r.asset_id) THEN r.close END) - 1, 4) AS total_return,
       ROUND(SQRT(AVG(r.r1 * r.r1) - AVG(r.r1) * AVG(r.r1)) * SQRT(252), 4) AS ann_vol,
       ROUND(MIN(r.close / r.peak - 1), 4) AS max_drawdown
FROM r JOIN assets a USING (asset_id)
GROUP BY a.asset_id;

CREATE VIEW v_model_scoreboard AS
SELECT task, feature_set, model_name,
       ROUND(AVG(accuracy), 4) AS avg_accuracy,
       ROUND(AVG(f1), 4) AS avg_f1,
       ROUND(AVG(roc_auc), 4) AS avg_auc,
       ROUND(AVG(ic), 4) AS avg_ic,
       RANK() OVER (PARTITION BY task, feature_set ORDER BY AVG(roc_auc) DESC) AS auc_rank
FROM model_runs
GROUP BY task, feature_set, model_name;

CREATE VIEW v_asset_accuracy AS
SELECT m.task, m.model_name, a.symbol, COUNT(*) AS n,
       ROUND(AVG(p.pred_up = p.actual_up), 4) AS accuracy
FROM predictions p
JOIN model_runs m USING (run_id)
JOIN assets a USING (asset_id)
GROUP BY m.task, m.model_name, a.symbol;

CREATE VIEW v_agent_daily AS
SELECT agent_id, snap_date, total_value,
       total_value / LAG(total_value) OVER w - 1 AS r,
       MAX(total_value) OVER (PARTITION BY agent_id ORDER BY snap_date ROWS UNBOUNDED PRECEDING) AS peak
FROM performance_snapshots
WINDOW w AS (PARTITION BY agent_id ORDER BY snap_date);

CREATE VIEW v_agent_perf AS
SELECT a.agent_id, a.name, MIN(d.snap_date) AS start_date, MAX(d.snap_date) AS end_date, COUNT(*) AS n_days,
       MAX(CASE WHEN d.snap_date = (SELECT MAX(snap_date) FROM performance_snapshots WHERE agent_id = a.agent_id) THEN d.total_value END) / a.starting_capital - 1 AS total_ret,
       POWER(MAX(CASE WHEN d.snap_date = (SELECT MAX(snap_date) FROM performance_snapshots WHERE agent_id = a.agent_id) THEN d.total_value END) / a.starting_capital, 252.0 / COUNT(*)) - 1 AS ann_ret,
       AVG(d.r) / SQRT(AVG(d.r * d.r) - AVG(d.r) * AVG(d.r)) * SQRT(252) AS sharpe,
       MIN(d.total_value / d.peak - 1) AS max_dd,
       (SELECT AVG(realized_pnl > 0) FROM trades WHERE agent_id = a.agent_id AND side = 'sell') AS win_rate,
       (SELECT COUNT(*) FROM trades WHERE agent_id = a.agent_id) AS n_trades,
       (SELECT SUM(notional) / 2 FROM trades WHERE agent_id = a.agent_id) / AVG(d.total_value) / (COUNT(*) / 252.0) AS turnover
FROM agents a JOIN v_agent_daily d USING (agent_id)
GROUP BY a.agent_id;

CREATE VIEW v_version_perf AS
WITH h AS (
    SELECT hist_id, agent_id, template, params, changed_on, triggered_by,
           COALESCE(LEAD(changed_on) OVER (PARTITION BY agent_id ORDER BY changed_on),
                    (SELECT MAX(snap_date) FROM performance_snapshots s WHERE s.agent_id = strategy_history.agent_id)) AS ended_on
    FROM strategy_history
)
SELECT a.name, h.hist_id, h.changed_on, h.ended_on, h.triggered_by, h.params,
       ROUND(s1.total_value / s0.total_value - 1, 4) AS period_ret,
       ROUND(POWER(s1.total_value / s0.total_value, 365.0 / MAX(julianday(h.ended_on) - julianday(h.changed_on), 1)) - 1, 4) AS ann_ret,
       RANK() OVER (PARTITION BY h.agent_id ORDER BY POWER(s1.total_value / s0.total_value, 365.0 / MAX(julianday(h.ended_on) - julianday(h.changed_on), 1)) DESC) AS version_rank
FROM h
JOIN agents a USING (agent_id)
JOIN performance_snapshots s0 ON s0.agent_id = h.agent_id AND s0.snap_date = h.changed_on
JOIN performance_snapshots s1 ON s1.agent_id = h.agent_id AND s1.snap_date = h.ended_on
WHERE h.ended_on > h.changed_on;

CREATE VIEW v_review_effect AS
WITH e AS (
    SELECT agent_id, snap_date, r, ROW_NUMBER() OVER (PARTITION BY agent_id ORDER BY snap_date) AS n
    FROM v_agent_daily
),
k AS (
    SELECT x.decision_id, x.agent_id, x.review_date, x.action, e.n AS n0
    FROM decisions x JOIN e ON e.agent_id = x.agent_id AND e.snap_date = x.review_date
)
SELECT a.name, k.decision_id, k.review_date, k.action,
       (SELECT AVG(r) FROM e WHERE e.agent_id = k.agent_id AND e.n BETWEEN k.n0 - 62 AND k.n0) AS avg_before,
       (SELECT AVG(r) FROM e WHERE e.agent_id = k.agent_id AND e.n BETWEEN k.n0 + 1 AND k.n0 + 63) AS avg_after,
       (SELECT COUNT(*) FROM e WHERE e.agent_id = k.agent_id AND e.n BETWEEN k.n0 + 1 AND k.n0 + 63) AS n_after
FROM k JOIN agents a USING (agent_id);

CREATE VIEW v_split_perf AS
WITH d AS (
    SELECT agent_id, r, CASE WHEN snap_date < '2014-01-01' THEN 'dev' ELSE 'test' END AS part
    FROM v_agent_daily WHERE r IS NOT NULL
)
SELECT a.name, d.part, COUNT(*) AS n_days,
       AVG(d.r) / SQRT(AVG(d.r * d.r) - AVG(d.r) * AVG(d.r)) * SQRT(252) AS sharpe
FROM d JOIN agents a USING (agent_id)
GROUP BY a.agent_id, d.part;
