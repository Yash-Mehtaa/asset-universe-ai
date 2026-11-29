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

SELECT asset_type, yr, ROUND(AVG(yr_ret), 4) AS avg_return
FROM (
    SELECT a.asset_type, a.symbol, SUBSTR(p.price_date, 1, 4) AS yr,
           MAX(CASE WHEN p.price_date = y.last_d THEN p.close END) / MAX(CASE WHEN p.price_date = y.first_d THEN p.close END) - 1 AS yr_ret
    FROM daily_prices p
    JOIN assets a USING (asset_id)
    JOIN (SELECT asset_id, SUBSTR(price_date, 1, 4) AS yr, MIN(price_date) AS first_d, MAX(price_date) AS last_d
          FROM daily_prices GROUP BY asset_id, SUBSTR(price_date, 1, 4)) y
      ON y.asset_id = p.asset_id AND y.yr = SUBSTR(p.price_date, 1, 4)
    GROUP BY a.asset_id, yr
)
WHERE yr BETWEEN '2013' AND '2016'
GROUP BY asset_type, yr
ORDER BY asset_type, yr;

SELECT a.asset_type, ROUND(AVG(f.up_5d), 4) AS share_up, COUNT(*) AS n_rows
FROM features f JOIN assets a USING (asset_id)
WHERE f.up_5d IS NOT NULL
GROUP BY a.asset_type;

SELECT * FROM v_asset_summary ORDER BY max_drawdown;

SELECT * FROM v_model_scoreboard ORDER BY auc_rank;

SELECT fold, model_name, ROUND(roc_auc, 4) AS roc_auc, RANK() OVER (PARTITION BY fold ORDER BY roc_auc DESC) AS rk
FROM model_runs
ORDER BY fold, rk;

SELECT m.model_name, p.pred_up, p.actual_up, COUNT(*) AS n
FROM predictions p JOIN model_runs m USING (run_id)
WHERE m.model_name = 'random_forest'
GROUP BY m.model_name, p.pred_up, p.actual_up
ORDER BY p.pred_up, p.actual_up;

SELECT check_name, result, COUNT(*) AS n_assets_or_rows
FROM data_quality_log
GROUP BY check_name, result
ORDER BY check_name, result;

SELECT c.cluster_id, GROUP_CONCAT(a.symbol, ' ') AS members, ROUND(AVG(c.ann_vol), 3) AS avg_ann_vol, ROUND(AVG(c.max_dd), 3) AS avg_max_dd
FROM asset_clusters c JOIN assets a USING (asset_id)
GROUP BY c.cluster_id
ORDER BY avg_ann_vol;
