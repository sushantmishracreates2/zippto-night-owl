
-- ==================================================
-- ZIP PTO NIGHT OWL: UNIT ECONOMICS
-- ==================================================

-- 1. ORDER-LEVEL REVENUE AND VARIABLE EXPENSES

CREATE OR REPLACE VIEW v_order_economics AS

SELECT
    o.*,

    c.gross_margin_on_goods,

    (o.gmv - o.discount)
        * c.gross_margin_on_goods
        AS merchandise_margin,

    (o.gmv - o.discount)
        * c.gross_margin_on_goods
        + o.delivery_fee
        AS net_revenue,

    r.rider_cost_per_order AS rider_cost,

    c.packaging_cost_per_order AS packaging_cost,

    r.rider_cost_per_order
        + c.packaging_cost_per_order
        AS variable_cost,

    (o.gmv - o.discount)
        * c.gross_margin_on_goods
        + o.delivery_fee
        - r.rider_cost_per_order
        - c.packaging_cost_per_order
        AS variable_contribution_margin

FROM fact_orders o

JOIN dim_rider_cost r
    ON o.order_hour = r.hour

CROSS JOIN dim_cost_config c;


-- ==================================================
-- 2. COMPLETE STORE-NIGHT LEDGER
-- ==================================================

CREATE OR REPLACE TABLE fact_store_nights AS

WITH calendar AS (

    SELECT CAST(night_date AS DATE) AS night_date

    FROM generate_series(
        DATE '2026-09-28',
        DATE '2026-11-22',
        INTERVAL 1 DAY
    ) AS t(night_date)

),

store_calendar AS (

    SELECT
        s.store_id,
        s.city,
        d.night_date

    FROM dim_stores s

    CROSS JOIN calendar d

    WHERE s.night_enabled = TRUE

),

night_aggregates AS (

    SELECT
        store_id,

        CAST(order_date AS DATE) AS night_date,

        COUNT(*) AS night_orders,

        SUM(gmv) AS gross_gmv,

        SUM(refund_amount) AS refund_amount,

        SUM(net_gmv) AS net_gmv,

        SUM(net_revenue) AS net_revenue,

        SUM(rider_cost) AS rider_cost,

        SUM(packaging_cost) AS packaging_cost,

        SUM(variable_contribution_margin)
            AS variable_margin

    FROM v_order_economics

    WHERE is_night = TRUE
      AND is_post_launch = TRUE

    GROUP BY
        store_id,
        CAST(order_date AS DATE)

)

SELECT

    sc.store_id,
    sc.city,
    sc.night_date,

    COALESCE(n.night_orders, 0) AS night_orders,

    COALESCE(n.gross_gmv, 0) AS gross_gmv,

    COALESCE(n.refund_amount, 0) AS refund_amount,

    COALESCE(n.net_gmv, 0) AS net_gmv,

    COALESCE(n.net_revenue, 0) AS net_revenue,

    COALESCE(n.rider_cost, 0) AS rider_cost,

    COALESCE(n.packaging_cost, 0) AS packaging_cost,

    COALESCE(n.variable_margin, 0) AS variable_margin,

    c.night_store_cost_per_store_per_night_inr
        AS fixed_store_cost,

    CASE
        WHEN COALESCE(n.night_orders, 0) > 0
        THEN c.night_store_cost_per_store_per_night_inr
             / n.night_orders
        ELSE NULL
    END AS fixed_cost_per_order,

    COALESCE(n.variable_margin, 0)
        - c.night_store_cost_per_store_per_night_inr
        AS contribution_margin

FROM store_calendar sc

LEFT JOIN night_aggregates n
    ON sc.store_id = n.store_id
    AND sc.night_date = n.night_date

CROSS JOIN dim_cost_config c;


-- ==================================================
-- 3. ALLOCATED ORDER-LEVEL CONTRIBUTION MARGIN
-- ==================================================

CREATE OR REPLACE VIEW v_order_margin AS

SELECT

    o.*,

    CASE
        WHEN o.is_night AND o.is_post_launch
        THEN sn.fixed_cost_per_order
        ELSE 0
    END AS allocated_store_cost,

    o.variable_contribution_margin -

    CASE
        WHEN o.is_night AND o.is_post_launch
        THEN sn.fixed_cost_per_order
        ELSE 0
    END AS contribution_margin

FROM v_order_economics o

LEFT JOIN fact_store_nights sn

    ON o.store_id = sn.store_id

    AND CAST(o.order_date AS DATE) = sn.night_date

    AND o.is_night = TRUE

    AND o.is_post_launch = TRUE;


-- ==================================================
-- 4. ZERO-ORDER STORE-NIGHT COSTS
-- ==================================================

CREATE OR REPLACE VIEW v_unallocated_night_cost AS

SELECT

    store_id,
    city,
    night_date,

    fixed_store_cost AS unallocated_cost

FROM fact_store_nights

WHERE night_orders = 0;


-- ==================================================
-- 5. CITY-LEVEL ECONOMICS
-- ==================================================

CREATE OR REPLACE VIEW v_city_economics AS

WITH order_totals AS (

    SELECT

        city,
        hour_band,

        COUNT(*) AS orders,

        SUM(gmv) AS gross_gmv,

        SUM(refund_amount) AS refund_amount,

        SUM(net_gmv) AS net_gmv,

        SUM(net_revenue) AS net_revenue,

        SUM(rider_cost) AS rider_cost,

        SUM(packaging_cost) AS packaging_cost,

        SUM(allocated_store_cost)
            AS allocated_store_cost,

        SUM(contribution_margin)
            AS allocated_contribution_margin

    FROM v_order_margin

    WHERE is_post_launch = TRUE

    GROUP BY city, hour_band

),

zero_order_costs AS (

    SELECT

        city,

        SUM(unallocated_cost) AS unallocated_cost

    FROM v_unallocated_night_cost

    GROUP BY city

),

adjusted AS (

    SELECT

        o.*,

        CASE
            WHEN o.hour_band = 'Night'
            THEN COALESCE(z.unallocated_cost, 0)
            ELSE 0
        END AS unallocated_store_cost

    FROM order_totals o

    LEFT JOIN zero_order_costs z
        ON o.city = z.city

)

SELECT

    *,

    allocated_store_cost
        + unallocated_store_cost
        AS total_store_cost,

    rider_cost
        + packaging_cost
        + allocated_store_cost
        + unallocated_store_cost
        AS total_operating_cost,

    allocated_contribution_margin
        - unallocated_store_cost
        AS total_contribution_margin,

    (
        allocated_contribution_margin
        - unallocated_store_cost
    ) / NULLIF(orders, 0)
        AS contribution_margin_per_order

FROM adjusted;


-- ==================================================
-- 6. HOUR-LEVEL ECONOMICS
-- ==================================================

CREATE OR REPLACE VIEW v_hourly_economics AS

SELECT

    city,

    order_hour,

    hour_band,

    COUNT(*) AS orders,

    SUM(gmv) AS gross_gmv,

    SUM(net_gmv) AS net_gmv,

    SUM(net_revenue) AS net_revenue,

    SUM(rider_cost) AS rider_cost,

    SUM(packaging_cost) AS packaging_cost,

    SUM(allocated_store_cost)
        AS allocated_store_cost,

    SUM(contribution_margin)
        AS allocated_contribution_margin,

    AVG(contribution_margin)
        AS allocated_margin_per_order

FROM v_order_margin

WHERE is_post_launch = TRUE

GROUP BY
    city,
    order_hour,
    hour_band;
