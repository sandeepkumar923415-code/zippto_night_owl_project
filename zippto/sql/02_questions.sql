-- Q1
SELECT count(*) delivered_orders FROM orders;
-- Q2
SELECT city, round(sum(gmv-refund),2) net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
-- Q3
SELECT round(100.0*avg(is_night::INT),2) night_share_pct FROM orders WHERE since_launch;
-- Q4
SELECT is_night, round(avg(gmv),2) aov FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q5
SELECT is_night, round(100.0*avg(on_time::INT),2) on_time_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q6
WITH a AS (SELECT is_night, count(*) n, sum(net_rev-rider-packaging) cm FROM orders WHERE since_launch GROUP BY 1)
SELECT is_night, round((cm - CASE WHEN is_night THEN (SELECT sum(cost) FROM store_nights) ELSE 0 END)/n,2) cm_per_order FROM a ORDER BY 1 DESC;
-- Q7
WITH o AS (SELECT city,count(*) n,sum(net_rev-rider-packaging) cm FROM orders WHERE since_launch AND is_night GROUP BY 1),
s AS (SELECT city,sum(cost) cost FROM store_nights GROUP BY 1)
SELECT city, round((cm-cost)/n,2) night_cm_per_order FROM o JOIN s USING(city) ORDER BY 2;
-- Q8
SELECT round(100.0*avg((n>=2)::INT),2) night_repeat_pct FROM (SELECT customer_id,count(*) n FROM orders WHERE since_launch AND is_night GROUP BY 1);
-- Q9
SELECT is_night, round(100*sum(refund)/sum(gmv),2) refund_rate_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q10
SELECT (SELECT count(*) FROM raw)-(SELECT count(*) FROM dedup) duplicate_rows_removed;
-- Q11
SELECT count(*) utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH u AS (SELECT experiment_group grp,count(*) users FROM read_csv('raw/experiment_assignment.csv') GROUP BY 1),
n AS (SELECT grp,count(*) orders FROM orders WHERE since_launch AND is_night GROUP BY 1),
r AS (SELECT grp,users,orders,orders*1.0/users per_user FROM u JOIN n USING(grp))
SELECT *, round(100*(per_user/max(per_user) FILTER (WHERE grp='control') OVER()-1),2) lift_pct FROM r ORDER BY grp;
