-- Names that must stay: the view names v_asset_summary, v_model_scoreboard, v_asset_accuracy and every table and column name they use. Nothing else here is a free name.

DROP VIEW IF EXISTS v_asset_summary;
DROP VIEW IF EXISTS v_model_scoreboard;
DROP VIEW IF EXISTS v_asset_accuracy;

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
SELECT model_name,
       ROUND(AVG(accuracy), 4) AS avg_accuracy,
       ROUND(AVG(f1), 4) AS avg_f1,
       ROUND(AVG(roc_auc), 4) AS avg_auc,
       RANK() OVER (ORDER BY AVG(roc_auc) DESC) AS auc_rank
FROM model_runs
GROUP BY model_name;

CREATE VIEW v_asset_accuracy AS
SELECT m.model_name, a.symbol, COUNT(*) AS n,
       ROUND(AVG(p.pred_up = p.actual_up), 4) AS accuracy
FROM predictions p
JOIN model_runs m USING (run_id)
JOIN assets a USING (asset_id)
GROUP BY m.model_name, a.symbol;
