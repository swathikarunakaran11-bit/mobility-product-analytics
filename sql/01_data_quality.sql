-- Data Quality Audit Queries (all anomaly counts should equal 0)

SELECT 'null_user_fields' AS check_name,
       COUNT(*) AS issue_count
FROM users
WHERE signup_date IS NULL OR country IS NULL OR platform IS NULL OR channel IS NULL

UNION ALL
SELECT 'orphan_events',
       COUNT(*)
FROM events e
LEFT JOIN users u ON e.user_id = u.user_id
WHERE u.user_id IS NULL

UNION ALL
SELECT 'orphan_orders',
       COUNT(*)
FROM orders o
LEFT JOIN users u ON o.user_id = u.user_id
WHERE u.user_id IS NULL

UNION ALL
SELECT 'negative_event_days',
       COUNT(*)
FROM events
WHERE days_since_signup < 0

UNION ALL
SELECT 'non_positive_order_values',
       COUNT(*)
FROM orders
WHERE order_value_usd <= 0 OR items_count <= 0

UNION ALL
SELECT 'experiment_variant_mismatch',
       COUNT(*)
FROM users u
JOIN experiments ex ON u.user_id = ex.user_id
WHERE u.experiment_group <> ex.variant;
