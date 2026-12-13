-- Acquisition Channel & Platform Segmentation

WITH user_rev AS (
    SELECT
        u.user_id,
        u.channel,
        u.platform,
        COUNT(o.order_id) AS orders_count,
        COALESCE(SUM(o.order_value_usd), 0.0) AS revenue_usd
    FROM users u
    LEFT JOIN orders o ON u.user_id = o.user_id
    GROUP BY u.user_id, u.channel, u.platform
)
SELECT
    channel,
    COUNT(*) AS users,
    SUM(CASE WHEN orders_count > 0 THEN 1 ELSE 0 END) AS converters,
    ROUND(100.0 * SUM(CASE WHEN orders_count > 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS conversion_pct,
    ROUND(SUM(revenue_usd) / COUNT(*), 2) AS arpu_usd,
    ROUND(SUM(revenue_usd), 2) AS total_revenue_usd
FROM user_rev
GROUP BY channel
ORDER BY arpu_usd DESC;

WITH user_rev AS (
    SELECT
        u.user_id,
        u.platform,
        COUNT(o.order_id) AS orders_count,
        COALESCE(SUM(o.order_value_usd), 0.0) AS revenue_usd
    FROM users u
    LEFT JOIN orders o ON u.user_id = o.user_id
    GROUP BY u.user_id, u.platform
)
SELECT
    platform,
    COUNT(*) AS users,
    SUM(CASE WHEN orders_count > 0 THEN 1 ELSE 0 END) AS converters,
    ROUND(100.0 * SUM(CASE WHEN orders_count > 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS conversion_pct,
    ROUND(SUM(revenue_usd) / COUNT(*), 2) AS arpu_usd
FROM user_rev
GROUP BY platform
ORDER BY conversion_pct DESC;
