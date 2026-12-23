
-- Q1: Total cleaned delivered orders across 16 weeks

SELECT COUNT(*) AS delivered_orders
FROM fact_orders;


-- Q2: Net GMV by city since launch, ranked

SELECT
    RANK() OVER (
        ORDER BY SUM(net_gmv) DESC
    ) AS city_rank,
    city,
    ROUND(SUM(net_gmv), 2) AS net_gmv
FROM v_post_launch_orders
GROUP BY city
ORDER BY city_rank;


-- Q3: Percentage of delivered orders placed at night
-- since launch

SELECT
    COUNT(*) AS total_orders,
    COUNT(*) FILTER (
        WHERE is_night
    ) AS night_orders,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE is_night)
        / NULLIF(COUNT(*), 0),
        2
    ) AS night_order_share_pct
FROM v_post_launch_orders;


-- Q4: Average order value, night vs day
-- AOV is based on gross GMV

SELECT
    hour_band,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS average_order_value
FROM v_post_launch_orders
GROUP BY hour_band
ORDER BY hour_band;


-- Q5: On-time delivery percentage, night vs day

SELECT
    hour_band,
    COUNT(*) AS total_orders,
    COUNT(*) FILTER (
        WHERE is_on_time
    ) AS on_time_orders,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE is_on_time)
        / NULLIF(COUNT(*), 0),
        2
    ) AS on_time_pct
FROM v_post_launch_orders
GROUP BY hour_band
ORDER BY hour_band;


-- Q6: Contribution margin per order, night vs day
-- Includes all incremental night store costs

SELECT
    hour_band,
    SUM(orders) AS orders,
    ROUND(SUM(net_revenue), 2) AS net_revenue,
    ROUND(SUM(total_operating_cost), 2)
        AS total_operating_cost,
    ROUND(SUM(total_contribution_margin), 2)
        AS total_contribution_margin,
    ROUND(
        SUM(total_contribution_margin)
        / NULLIF(SUM(orders), 0),
        2
    ) AS margin_per_order
FROM v_city_economics
GROUP BY hour_band
ORDER BY hour_band;


-- Q7: City with the most negative night margin per order

SELECT
    city,
    orders,
    ROUND(total_contribution_margin, 2)
        AS total_contribution_margin,
    ROUND(contribution_margin_per_order, 2)
        AS margin_per_order
FROM v_city_economics
WHERE hour_band = 'Night'
ORDER BY contribution_margin_per_order ASC
LIMIT 1;


-- Q8: Night customer repeat rate
-- Denominator: customers with at least one night order
-- Numerator: customers with at least two night orders

WITH customer_night_orders AS (

    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM v_night_orders
    GROUP BY customer_id

)

SELECT
    COUNT(*) AS night_customers,
    COUNT(*) FILTER (
        WHERE night_orders >= 2
    ) AS repeat_customers,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE night_orders >= 2
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS repeat_rate_pct
FROM customer_night_orders;


-- Q9: Refunded GMV as a percentage of gross GMV
-- Night vs day

SELECT
    hour_band,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2)
        AS refunded_gmv,
    ROUND(
        100.0 * SUM(refund_amount)
        / NULLIF(SUM(gmv), 0),
        2
    ) AS refunded_gmv_pct
FROM v_post_launch_orders
GROUP BY hour_band
ORDER BY hour_band;


-- Q10: Total duplicate rows removed

SELECT
    CAST(metric_value AS BIGINT)
        AS duplicate_rows_removed
FROM cleaning_metadata
WHERE metric = 'total_duplicates_removed';


-- Q11: Number of raw UTC timestamp rows

SELECT
    CAST(metric_value AS BIGINT)
        AS raw_utc_rows
FROM cleaning_metadata
WHERE metric = 'raw_utc_rows';


-- Q12: Night orders per assigned user and experiment lift
-- Include assigned users who placed zero orders

WITH customer_night_orders AS (

    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM v_night_orders
    GROUP BY customer_id

),

assigned_users AS (

    SELECT
        e.customer_id,
        e.experiment_group,
        COALESCE(n.night_orders, 0) AS night_orders
    FROM dim_experiment e

    LEFT JOIN customer_night_orders n
        ON e.customer_id = n.customer_id

),

group_metrics AS (

    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(night_orders) AS total_night_orders,
        AVG(night_orders) AS orders_per_assigned_user
    FROM assigned_users
    GROUP BY experiment_group

),

control_baseline AS (

    SELECT
        orders_per_assigned_user AS control_frequency
    FROM group_metrics
    WHERE experiment_group = 'control'

)

SELECT
    g.experiment_group,
    g.assigned_users,
    g.total_night_orders,
    ROUND(g.orders_per_assigned_user, 6)
        AS orders_per_assigned_user,
    ROUND(
        100.0 * (
            g.orders_per_assigned_user
            - c.control_frequency
        ) / NULLIF(c.control_frequency, 0),
        2
    ) AS lift_vs_control_pct
FROM group_metrics g
CROSS JOIN control_baseline c
ORDER BY g.experiment_group;
