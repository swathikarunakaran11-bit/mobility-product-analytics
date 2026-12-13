-- Day 1, Day 7, Day 30 Retention & Monthly Signup Cohorts

SELECT
    COUNT(DISTINCT u.user_id) AS total_users,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN e.days_since_signup = 1 THEN u.user_id END) / COUNT(DISTINCT u.user_id), 2) AS d1_retention_pct,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN e.days_since_signup BETWEEN 7 AND 8 THEN u.user_id END) / COUNT(DISTINCT u.user_id), 2) AS d7_retention_pct,
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN e.days_since_signup BETWEEN 30 AND 31 THEN u.user_id END) / COUNT(DISTINCT u.user_id), 2) AS d30_retention_pct
FROM users u
LEFT JOIN events e ON u.user_id = e.user_id;

WITH cohorts AS (
    SELECT
        u.user_id,
        SUBSTR(u.signup_date, 1, 7) AS cohort_month,
        MAX(CASE WHEN e.days_since_signup = 1 THEN 1 ELSE 0 END) AS active_d1,
        MAX(CASE WHEN e.days_since_signup BETWEEN 7 AND 8 THEN 1 ELSE 0 END) AS active_d7,
        MAX(CASE WHEN e.days_since_signup BETWEEN 14 AND 15 THEN 1 ELSE 0 END) AS active_d14,
        MAX(CASE WHEN e.days_since_signup BETWEEN 30 AND 31 THEN 1 ELSE 0 END) AS active_d30
    FROM users u
    LEFT JOIN events e ON u.user_id = e.user_id
    GROUP BY u.user_id, SUBSTR(u.signup_date, 1, 7)
)
SELECT
    cohort_month,
    COUNT(*) AS cohort_size,
    ROUND(100.0 * AVG(active_d1), 1) AS d1_pct,
    ROUND(100.0 * AVG(active_d7), 1) AS d7_pct,
    ROUND(100.0 * AVG(active_d14), 1) AS d14_pct,
    ROUND(100.0 * AVG(active_d30), 1) AS d30_pct
FROM cohorts
GROUP BY cohort_month
ORDER BY cohort_month;
