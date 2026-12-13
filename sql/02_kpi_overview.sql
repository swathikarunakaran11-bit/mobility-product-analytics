-- Executive KPI Overview

WITH user_orders AS (
    SELECT
        u.user_id,
        COUNT(o.order_id) AS order_count,
        COALESCE(SUM(o.order_value_usd), 0.0) AS total_revenue
    FROM users u
    LEFT JOIN orders o ON u.user_id = o.user_id
    GROUP BY u.user_id
)
SELECT
    COUNT(*) AS total_users,
    SUM(CASE WHEN order_count > 0 THEN 1 ELSE 0 END) AS paying_users,
    SUM(order_count) AS total_orders,
    ROUND(SUM(total_revenue), 2) AS total_revenue_usd,
    ROUND(100.0 * SUM(CASE WHEN order_count > 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS user_conversion_pct,
    ROUND(SUM(total_revenue) / COUNT(*), 2) AS arpu_usd,
    ROUND(SUM(total_revenue) / NULLIF(SUM(CASE WHEN order_count > 0 THEN 1 ELSE 0 END), 0), 2) AS arppu_usd,
    ROUND(SUM(total_revenue) / NULLIF(SUM(order_count), 0), 2) AS aov_usd
FROM user_orders;
