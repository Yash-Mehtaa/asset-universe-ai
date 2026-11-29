-- Names that must stay: the features table and its columns (src/model.py and src/sim.py read them). Names that can change: the CTE names b, s, m, f, z and the window names w, w5, w14, w20, w60.

DELETE FROM features;

INSERT INTO features (asset_id, price_date, ret_1d, ret_5d, ret_20d, ret_60d, ma_ratio, vol_20, rsi_14, vol_chg, mkt_ret_5d, rel_ret_20, rank_ret_20, dist_hi_60, fwd_ret_5d, up_5d, rel_up_5d)
WITH b AS (
    SELECT asset_id, price_date, close, volume,
           ROW_NUMBER() OVER w AS rn,
           close / LAG(close, 1) OVER w - 1 AS r1,
           close / LAG(close, 5) OVER w - 1 AS r5,
           close / LAG(close, 20) OVER w - 1 AS r20,
           close / LAG(close, 60) OVER w - 1 AS r60,
           MAX(close - LAG(close, 1) OVER w, 0) AS g,
           MAX(LAG(close, 1) OVER w - close, 0) AS l,
           LEAD(close, 5) OVER w / close - 1 AS f5
    FROM daily_prices
    WINDOW w AS (PARTITION BY asset_id ORDER BY price_date)
),
s AS (
    SELECT *,
           AVG(close) OVER w5 AS m5,
           AVG(close) OVER w20 AS m20,
           AVG(r1 * r1) OVER w20 AS a2,
           AVG(r1) OVER w20 AS a1,
           AVG(g) OVER w14 AS ag,
           AVG(l) OVER w14 AS al,
           AVG(volume) OVER w20 AS av,
           MAX(close) OVER w60 AS hi
    FROM b
    WINDOW w5 AS (PARTITION BY asset_id ORDER BY price_date ROWS BETWEEN 4 PRECEDING AND CURRENT ROW),
           w14 AS (PARTITION BY asset_id ORDER BY price_date ROWS BETWEEN 13 PRECEDING AND CURRENT ROW),
           w20 AS (PARTITION BY asset_id ORDER BY price_date ROWS BETWEEN 19 PRECEDING AND CURRENT ROW),
           w60 AS (PARTITION BY asset_id ORDER BY price_date ROWS BETWEEN 59 PRECEDING AND CURRENT ROW)
),
m AS (
    SELECT price_date, r5 AS mr5, r20 AS mr20
    FROM b
    WHERE asset_id = (SELECT asset_id FROM assets WHERE symbol = 'SPY')
),
f AS (
    SELECT s.*, m.mr5, m.mr20,
           PERCENT_RANK() OVER (PARTITION BY s.price_date ORDER BY s.r20) AS pr
    FROM s JOIN m USING (price_date)
    WHERE s.rn > 60
),
z AS (
    SELECT asset_id, price_date,
           PERCENT_RANK() OVER (PARTITION BY price_date ORDER BY f5) AS fr
    FROM f
    WHERE f5 IS NOT NULL
)
SELECT f.asset_id, f.price_date, r1, r5, r20, r60,
       m5 / m20 - 1,
       SQRT(MAX(a2 - a1 * a1, 0)),
       CASE WHEN al = 0 AND ag = 0 THEN 50.0 WHEN al = 0 THEN 100.0 ELSE 100.0 - 100.0 / (1.0 + ag / al) END,
       COALESCE(volume / NULLIF(av, 0) - 1, 0),
       mr5, r20 - mr20, pr, close / hi - 1, f5,
       CASE WHEN f5 IS NULL THEN NULL WHEN f5 > 0 THEN 1 ELSE 0 END,
       CASE WHEN z.fr IS NULL THEN NULL WHEN z.fr > 0.5 THEN 1 ELSE 0 END
FROM f LEFT JOIN z USING (asset_id, price_date);
