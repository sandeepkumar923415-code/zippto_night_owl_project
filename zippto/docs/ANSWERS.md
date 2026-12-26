# Answer table

## Q1

```
 delivered_orders
           316981
```
```sql
SELECT count(*) delivered_orders FROM orders;
```

## Q2

```
     city     net_gmv
Bengaluru 32123771.74
   Mumbai 29164027.49
 Gurugram 17017372.66
Hyderabad 16815852.52
```
```sql
SELECT city, round(sum(gmv-refund),2) net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
```

## Q3

```
 night_share_pct
           16.89
```
```sql
SELECT round(100.0*avg(is_night::INT),2) night_share_pct FROM orders WHERE since_launch;
```

## Q4

```
 is_night    aov
     True 475.08
    False 575.30
```
```sql
SELECT is_night, round(avg(gmv),2) aov FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q5

```
 is_night  on_time_pct
     True        80.31
    False        66.58
```
```sql
SELECT is_night, round(100.0*avg(on_time::INT),2) on_time_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q6

```
 is_night  cm_per_order
     True        -21.52
    False         97.17
```
```sql
WITH a AS (SELECT is_night, count(*) n, sum(net_rev-rider-packaging) cm FROM orders WHERE since_launch GROUP BY 1)
SELECT is_night, round((cm - CASE WHEN is_night THEN (SELECT sum(cost) FROM store_nights) ELSE 0 END)/n,2) cm_per_order FROM a ORDER BY 1 DESC;
```

## Q7

```
     city  night_cm_per_order
Hyderabad              -52.14
 Gurugram              -50.65
   Mumbai               -9.41
Bengaluru               -1.77
```
```sql
WITH o AS (SELECT city,count(*) n,sum(net_rev-rider-packaging) cm FROM orders WHERE since_launch AND is_night GROUP BY 1),
s AS (SELECT city,sum(cost) cost FROM store_nights GROUP BY 1)
SELECT city, round((cm-cost)/n,2) night_cm_per_order FROM o JOIN s USING(city) ORDER BY 2;
```

## Q8

```
 night_repeat_pct
            85.72
```
```sql
SELECT round(100.0*avg((n>=2)::INT),2) night_repeat_pct FROM (SELECT customer_id,count(*) n FROM orders WHERE since_launch AND is_night GROUP BY 1);
```

## Q9

```
 is_night  refund_rate_pct
     True             2.72
    False             1.81
```
```sql
SELECT is_night, round(100*sum(refund)/sum(gmv),2) refund_rate_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q10

```
 duplicate_rows_removed
                   3702
```
```sql
SELECT (SELECT count(*) FROM raw)-(SELECT count(*) FROM dedup) duplicate_rows_removed;
```

## Q11

```
 utc_rows
   102224
```
```sql
SELECT count(*) utc_rows FROM raw WHERE created_at LIKE '%Z';
```

## Q12

```
          grp  users  orders  per_user  lift_pct
      control  20902   13589  0.650129      0.00
free_delivery  21098   15754  0.746706     14.85
```
```sql
WITH u AS (SELECT experiment_group grp,count(*) users FROM read_csv('raw/experiment_assignment.csv') GROUP BY 1),
n AS (SELECT grp,count(*) orders FROM orders WHERE since_launch AND is_night GROUP BY 1),
r AS (SELECT grp,users,orders,orders*1.0/users per_user FROM u JOIN n USING(grp))
SELECT *, round(100*(per_user/max(per_user) FILTER (WHERE grp='control') OVER()-1),2) lift_pct FROM r ORDER BY grp;
```