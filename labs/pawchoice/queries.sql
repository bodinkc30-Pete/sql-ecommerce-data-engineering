-- Use the private SQLite database only. Do not publish actual output.
-- One row per order; never sum Order Amount from order item grain.
SELECT status, COUNT(*) AS orders, SUM(amount_satang) AS order_amount_satang
FROM latest_orders GROUP BY status ORDER BY orders DESC;

-- One row per SKU in an order; item measure is a different grain.
SELECT COUNT(*) AS item_rows, SUM(quantity) AS units, SUM(subtotal_satang) AS item_subtotal_satang
FROM latest_items;

-- GMV control, one row per report month.
SELECT m.month, m.gmv_satang AS reported, SUM(d.gmv_satang) AS daily_sum,
       m.gmv_satang - SUM(d.gmv_satang) AS difference
FROM sales_monthly m JOIN sales_daily d ON substr(d.day,1,7)=m.month
GROUP BY m.month,m.gmv_satang;

-- Review refund conflicts without pretending blank/conflicting values are zero.
SELECT refund_flag,COUNT(*) AS orders FROM latest_orders GROUP BY refund_flag;

-- Source date comparison: not settlement or proven GMV equality.
SELECT * FROM daily_comparison ORDER BY day;

-- Pipeline audit and incremental skips.
SELECT run_id,kind,status,rows,error_code,started_at,finished_at
FROM runs ORDER BY started_at;
