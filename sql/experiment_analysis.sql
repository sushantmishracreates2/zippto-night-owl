
-- One row per assigned customer.
-- Customers with zero orders remain in the experiment.

CREATE OR REPLACE VIEW v_experiment_customers AS

WITH pre_launch AS (

    SELECT
        customer_id,
        COUNT(*) AS pre_orders,
        SUM(gmv) AS pre_gmv,
        SUM(variable_contribution_margin) AS pre_margin

    FROM v_order_economics

    WHERE is_post_launch = FALSE

    GROUP BY customer_id

),

post_launch AS (

    SELECT
        customer_id,

        COUNT(*) FILTER (
            WHERE is_night
        ) AS night_orders,

        COUNT(*) FILTER (
            WHERE NOT is_night
        ) AS day_orders,

        SUM(gmv) FILTER (
            WHERE is_night
        ) AS night_gmv,

        SUM(gmv) FILTER (
            WHERE NOT is_night
        ) AS day_gmv,

        SUM(refund_amount) FILTER (
            WHERE is_night
        ) AS night_refunds,

        SUM(discount) FILTER (
            WHERE is_night
        ) AS night_discounts,

        SUM(delivery_fee) FILTER (
            WHERE is_night
        ) AS night_delivery_fees,

        SUM(net_revenue) FILTER (
            WHERE is_night
        ) AS night_revenue,

        SUM(variable_contribution_margin) FILTER (
            WHERE is_night
        ) AS night_variable_margin,

        SUM(allocated_store_cost) FILTER (
            WHERE is_night
        ) AS night_allocated_store_cost,

        SUM(contribution_margin) FILTER (
            WHERE is_night
        ) AS night_margin,

        SUM(contribution_margin) FILTER (
            WHERE NOT is_night
        ) AS day_margin

    FROM v_order_margin

    WHERE is_post_launch = TRUE

    GROUP BY customer_id

)

SELECT

    e.customer_id,
    e.experiment_group,
    c.city,
    c.signup_date,
    e.assigned_at,

    COALESCE(p.pre_orders, 0) AS pre_orders,
    COALESCE(p.pre_gmv, 0) AS pre_gmv,
    COALESCE(p.pre_margin, 0) AS pre_margin,

    COALESCE(a.night_orders, 0) AS night_orders,
    COALESCE(a.day_orders, 0) AS day_orders,

    COALESCE(a.night_gmv, 0) AS night_gmv,
    COALESCE(a.day_gmv, 0) AS day_gmv,

    COALESCE(a.night_refunds, 0) AS night_refunds,
    COALESCE(a.night_discounts, 0) AS night_discounts,

    COALESCE(a.night_delivery_fees, 0)
        AS night_delivery_fees,

    COALESCE(a.night_revenue, 0)
        AS night_revenue,

    COALESCE(a.night_variable_margin, 0)
        AS night_variable_margin,

    COALESCE(a.night_allocated_store_cost, 0)
        AS night_allocated_store_cost,

    COALESCE(a.night_margin, 0)
        AS night_margin,

    COALESCE(a.day_margin, 0)
        AS day_margin,

    CASE
        WHEN COALESCE(a.night_orders, 0) > 0
        THEN 1 ELSE 0
    END AS night_converted,

    CASE
        WHEN COALESCE(a.night_orders, 0) >= 2
        THEN 1 ELSE 0
    END AS night_repeated

FROM dim_experiment e

JOIN dim_customers c
    ON e.customer_id = c.customer_id

LEFT JOIN pre_launch p
    ON e.customer_id = p.customer_id

LEFT JOIN post_launch a
    ON e.customer_id = a.customer_id;


-- Complete customer-week experiment dataset.
-- Includes zero-order customer-weeks.

CREATE OR REPLACE VIEW v_experiment_weekly AS

WITH weeks AS (

    SELECT week_number
    FROM generate_series(9, 16)
        AS t(week_number)

),

weekly_orders AS (

    SELECT
        customer_id,
        week_number,

        COUNT(*) AS night_orders,

        SUM(gmv) AS night_gmv,

        SUM(delivery_fee) AS delivery_fees,

        SUM(variable_contribution_margin)
            AS variable_margin,

        SUM(contribution_margin)
            AS allocated_margin

    FROM v_order_margin

    WHERE is_post_launch = TRUE
      AND is_night = TRUE

    GROUP BY customer_id, week_number

)

SELECT
    e.customer_id,
    e.experiment_group,
    w.week_number,
    w.week_number - 8 AS experiment_week,

    COALESCE(o.night_orders, 0) AS night_orders,

    COALESCE(o.night_gmv, 0) AS night_gmv,

    COALESCE(o.delivery_fees, 0) AS delivery_fees,

    COALESCE(o.variable_margin, 0) AS variable_margin,

    COALESCE(o.allocated_margin, 0) AS allocated_margin

FROM dim_experiment e

CROSS JOIN weeks w

LEFT JOIN weekly_orders o
    ON e.customer_id = o.customer_id
    AND w.week_number = o.week_number;
