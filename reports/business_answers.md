# Zippto: Mandatory Business Questions

All monetary values are in INR.

Analysis uses validated delivered orders.

Night delivery: 00:00–04:00 IST.

Post-launch period: 28 September to 22 November 2026.

## Q1: Total cleaned delivered orders across 16 weeks

### SQL Query

```sql
SELECT COUNT(*) AS delivered_orders
FROM fact_orders;
```

### Result

| delivered_orders |
| --- |
| 316981 |

## Q2: Net GMV by city since launch, ranked

### SQL Query

```sql
SELECT
    RANK() OVER (
        ORDER BY SUM(net_gmv) DESC
    ) AS city_rank,
    city,
    ROUND(SUM(net_gmv), 2) AS net_gmv
FROM v_post_launch_orders
GROUP BY city
ORDER BY city_rank;
```

### Result

| city_rank | city | net_gmv |
| --- | --- | --- |
| 1 | Bengaluru | 32123771.74 |
| 2 | Mumbai | 29164027.49 |
| 3 | Gurugram | 17017372.66 |
| 4 | Hyderabad | 16815852.52 |

## Q3: Percentage of delivered orders placed at night

### SQL Query

```sql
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
```

### Result

| total_orders | night_orders | night_order_share_pct |
| --- | --- | --- |
| 173726 | 29343 | 16.89 |

## Q4: Average order value, night vs day

### SQL Query

```sql
-- AOV is based on gross GMV

SELECT
    hour_band,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS average_order_value
FROM v_post_launch_orders
GROUP BY hour_band
ORDER BY hour_band;
```

### Result

| hour_band | orders | average_order_value |
| --- | --- | --- |
| Day | 144383 | 575.3 |
| Night | 29343 | 475.08 |

## Q5: On-time delivery percentage, night vs day

### SQL Query

```sql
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
```

### Result

| hour_band | total_orders | on_time_orders | on_time_pct |
| --- | --- | --- | --- |
| Day | 144383 | 96136 | 66.58 |
| Night | 29343 | 23566 | 80.31 |

## Q6: Contribution margin per order, night vs day

### SQL Query

```sql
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
```

### Result

| hour_band | orders | net_revenue | total_operating_cost | total_contribution_margin | margin_per_order |
| --- | --- | --- | --- | --- | --- |
| Day | 144383.0 | 20067264.76 | 6036951.0 | 14030313.76 | 97.17 |
| Night | 29343.0 | 3336581.57 | 3968095.0 | -631513.43 | -21.52 |

## Q7: City with the most negative night margin per order

### SQL Query

```sql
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
```

### Result

| city | orders | total_contribution_margin | margin_per_order |
| --- | --- | --- | --- |
| Hyderabad | 5061 | -263896.17 | -52.14 |

## Q8: Night customer repeat rate

### SQL Query

```sql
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
```

### Result

| night_customers | repeat_customers | repeat_rate_pct |
| --- | --- | --- |
| 8968 | 7687 | 85.72 |

## Q9: Refunded GMV as a percentage of gross GMV

### SQL Query

```sql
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
```

### Result

| hour_band | gross_gmv | refunded_gmv | refunded_gmv_pct |
| --- | --- | --- | --- |
| Day | 83063651.18 | 1503782.75 | 1.81 |
| Night | 13940154.26 | 378998.28 | 2.72 |

## Q10: Total duplicate rows removed

### SQL Query

```sql
SELECT
    CAST(metric_value AS BIGINT)
        AS duplicate_rows_removed
FROM cleaning_metadata
WHERE metric = 'total_duplicates_removed';
```

### Result

| duplicate_rows_removed |
| --- |
| 3702 |

## Q11: Number of raw UTC timestamp rows

### SQL Query

```sql
SELECT
    CAST(metric_value AS BIGINT)
        AS raw_utc_rows
FROM cleaning_metadata
WHERE metric = 'raw_utc_rows';
```

### Result

| raw_utc_rows |
| --- |
| 102224 |

## Q12: Night orders per assigned user and experiment lift

### SQL Query

```sql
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
```

### Result

| experiment_group | assigned_users | total_night_orders | orders_per_assigned_user | lift_vs_control_pct |
| --- | --- | --- | --- | --- |
| control | 20902 | 13589.0 | 0.650129 | 0.0 |
| free_delivery | 21098 | 15754.0 | 0.746706 | 14.85 |
