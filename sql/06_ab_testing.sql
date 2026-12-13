-- A/B Experiment Summary: one_page_express_checkout

WITH user_outcomes AS (
    SELECT
        ex.variant,
        u.user_id,
        MAX(CASE WHEN e.event_name = 'checkout_started' THEN 1 ELSE 0 END) AS reached_checkout,
        CASE WHEN COUNT(o.order_id) > 0 THEN 1 ELSE 0 END AS converted,
        COALESCE(SUM(o.order_value_usd), 0.0) AS revenue_usd
    FROM experiments ex
    JOIN users u ON ex.user_id = u.user_id
    LEFT JOIN events e ON u.user_id = e.user_id
    LEFT JOIN orders o ON u.user_id = o.user_id
    GROUP BY ex.variant, u.user_id
)
SELECT
    variant,
    COUNT(*) AS users,
    SUM(reached_checkout) AS checkout_starters,
    SUM(converted) AS converted_users,
    ROUND(100.0 * SUM(converted) / COUNT(*), 2) AS conversion_rate_pct,
    ROUND(SUM(revenue_usd) / COUNT(*), 2) AS arpu_usd,
    ROUND(SUM(revenue_usd), 2) AS total_revenue_usd
FROM user_outcomes
GROUP BY variant
ORDER BY variant;
