-- Names that must stay: the features table and its columns (src/model.py reads them). Names that can change: the CTE names b and s and the window names w, w5, w14, w20.

DELETE FROM features;

INSERT INTO features (asset_id, price_date, ret_1d, ret_5d, ret_20d, ma_ratio, vol_20, rsi_14, vol_chg, up_5d)
WITH b AS (
    SELECT asset_id, price_date, close, volume,
           ROW_NUMBER() OVER w AS rn,
           close / LAG(close, 1) OVER w - 1 AS r1,
           close / LAG(close, 5) OVER w - 1 AS r5,
           close / LAG(close, 20) OVER w - 1 AS r20,
           MAX(close - LAG(close, 1) OVER w, 0) AS g,
           MAX(LAG(close, 1) OVER w - close, 0) AS l,
           LEAD(close, 5) OVER w AS cf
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
           AVG(volume) OVER w20 AS av
    FROM b
    WINDOW w5 AS (PARTITION BY asset_id ORDER BY price_date ROWS BETWEEN 4 PRECEDING AND CURRENT ROW),
           w14 AS (PARTITION BY asset_id ORDER BY price_date ROWS BETWEEN 13 PRECEDING AND CURRENT ROW),
           w20 AS (PARTITION BY asset_id ORDER BY price_date ROWS BETWEEN 19 PRECEDING AND CURRENT ROW)
)
SELECT asset_id, price_date, r1, r5, r20,
       m5 / m20 - 1,
       SQRT(MAX(a2 - a1 * a1, 0)),
       CASE WHEN al = 0 THEN 100.0 ELSE 100.0 - 100.0 / (1.0 + ag / al) END,
       volume / av - 1,
       CASE WHEN cf IS NULL THEN NULL WHEN cf > close THEN 1 ELSE 0 END
FROM s
WHERE rn > 20;
