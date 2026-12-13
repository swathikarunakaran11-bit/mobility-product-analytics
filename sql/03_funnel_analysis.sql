-- User-Level Shopping & Checkout Funnel with Step Drop-off

WITH funnel_stages AS (
    SELECT 'app_visit' AS stage, 1 AS stage_order, COUNT(DISTINCT user_id) AS users_reached
    FROM events WHERE event_name = 'app_visit'
    UNION ALL
    SELECT 'product_view', 2, COUNT(DISTINCT user_id)
    FROM events WHERE event_name = 'product_view'
    UNION ALL
    SELECT 'add_to_cart', 3, COUNT(DISTINCT user_id)
    FROM events WHERE event_name = 'add_to_cart'
    UNION ALL
    SELECT 'checkout_started', 4, COUNT(DISTINCT user_id)
    FROM events WHERE event_name = 'checkout_started'
    UNION ALL
    SELECT 'order_completed', 5, COUNT(DISTINCT user_id)
    FROM events WHERE event_name = 'order_completed'
),
with_lags AS (
    SELECT
        stage,
        stage_order,
        users_reached,
        LAG(users_reached) OVER (ORDER BY stage_order) AS prev_stage_users,
        FIRST_VALUE(users_reached) OVER (ORDER BY stage_order) AS top_users
    FROM funnel_stages
)
SELECT
    stage,
    users_reached,
    ROUND(100.0 * users_reached / top_users, 2) AS pct_of_top,
    COALESCE(ROUND(100.0 * (prev_stage_users - users_reached) / prev_stage_users, 2), 0.0) AS step_drop_off_pct
FROM with_lags
ORDER BY stage_order;
