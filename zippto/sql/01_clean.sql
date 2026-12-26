-- IST conversion: legacy_pos rows end in Z (UTC) -> +5h30; app rows are already IST
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('raw/orders.csv', types={'created_at':'VARCHAR'});
CREATE OR REPLACE TABLE typed AS SELECT * REPLACE (
 CASE WHEN lower(trim(city)) IN ('mumbai','bombay') THEN 'Mumbai'
      WHEN lower(trim(city)) IN ('bengaluru','bangalore','blr') THEN 'Bengaluru'
      WHEN lower(trim(city)) IN ('gurugram','gurgaon') THEN 'Gurugram'
      WHEN lower(trim(city)) IN ('hyderabad','hyd') THEN 'Hyderabad' END AS city),
 CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP)
  + CASE WHEN created_at LIKE '%Z' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ts_ist
 FROM raw;
CREATE OR REPLACE TABLE dedup AS SELECT * FROM typed
 QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system)=1;
CREATE OR REPLACE TABLE notest AS SELECT * FROM dedup WHERE NOT is_test;
CREATE OR REPLACE TABLE refunds AS SELECT regexp_replace(order_id,'-R$','') order_id, -sum(gmv) refund
 FROM notest WHERE status='REFUNDED' GROUP BY 1;
CREATE OR REPLACE TABLE orders AS
 SELECT o.order_id,o.customer_id,o.store_id,o.city,o.ts_ist,o.gmv,o.discount,o.delivery_fee,o.promo_code,
  coalesce(r.refund,0) refund, o.delivered_minutes<=o.promised_minutes AS on_time, o.delivered_minutes,
  hour(o.ts_ist) hr, hour(o.ts_ist)<4 AS is_night, o.ts_ist>=TIMESTAMP '2026-09-28' AS since_launch,
  CAST(o.ts_ist AS DATE) d, date_diff('day',DATE '2026-08-03',CAST(o.ts_ist AS DATE))//7+1 AS week,
  e.experiment_group grp,
  0.22*(o.gmv-o.discount)+o.delivery_fee AS net_rev, c.rider_cost_per_order rider, 7.0 packaging
 FROM notest o LEFT JOIN refunds r USING(order_id)
 LEFT JOIN read_csv('raw/experiment_assignment.csv') e USING(customer_id)
 JOIN read_csv('raw/cost_rider_by_hour.csv') c ON c.hour=hour(o.ts_ist)
 WHERE o.status='DELIVERED';
-- every night-enabled store x every night since launch (keeps zero-order nights)
CREATE OR REPLACE TABLE store_nights AS
 SELECT s.store_id,s.city,CAST(g.d AS DATE) d, 2300.0 cost
 FROM read_csv('raw/stores.csv') s,
 generate_series(TIMESTAMP '2026-09-28',(SELECT CAST(max(d) AS TIMESTAMP) FROM orders),INTERVAL 1 DAY) g(d)
 WHERE s.night_enabled;
