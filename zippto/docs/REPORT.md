# Zippto Night Owl: Analysis Report
## Data quality (M1)
| Issue | Rows affected | Fix |
|---|---|---|
| Duplicate order IDs (both source systems) | 3,702 removed | One row per order_id; copies agree on time, GMV, status and city |
| UTC and IST mixed | 102,224 raw rows in UTC | Added 5h30 to legacy_pos rows |
| City spellings and trailing spaces | about 1 lakh raw rows | Trim, lowercase, map to 4 cities |
| Test orders | 900 after de-duplication | Removed (is_test) |
| Cancelled orders | 8,661 | Excluded |
| Refunds as negative rows | 10,005 | Joined to parent order by ID; no orphans |

Counts: 340,249 raw, 336,547 after de-duplication, 335,647 after removing tests, 316,981 delivered.
## Unit economics (M2)
Net revenue = 22% of (GMV - discount) + delivery fee. Less rider, ₹7 packaging and ₹2,300 per night store-night. Refunds are not in the cost sheet's formula, so they are shown separately (after_refunds). No orders fall between 04:00 and 06:00.

| city | band | orders | cm_per_order | after_refunds |
| Bengaluru | 00-04 night | 10070 | -1.77 | -15.06 |
| Bengaluru | 06-22 | 43722 | 97.91 | 87.43 |
| Bengaluru | 22-24 | 4957 | 88.85 | 78.07 |
| Gurugram | 00-04 night | 5239 | -50.65 | -63.53 |
| Gurugram | 06-22 | 23159 | 98.46 | 87.97 |
| Gurugram | 22-24 | 2611 | 90.26 | 81.07 |
| Hyderabad | 00-04 night | 5061 | -52.14 | -63.64 |
| Hyderabad | 06-22 | 23025 | 97.78 | 87.64 |
| Hyderabad | 22-24 | 2556 | 91.37 | 81.36 |
| Mumbai | 00-04 night | 8973 | -9.41 | -22.73 |
| Mumbai | 06-22 | 39821 | 97.91 | 87.52 |
| Mumbai | 22-24 | 4532 | 90.41 | 78.77 |

Night orders are not margin-positive: -₹21.52 per order (-₹34.44 after refunds). Before store cost they earn ₹48.71, but the store adds ₹70.23 per order.
## The 12 questions (M3)
Queries are in docs/ANSWERS.md and sql/02_questions.sql.

| Question | Answer |
|---|---|
| 1 Delivered orders | 316,981 |
| 2 Net GMV by city since launch | Bengaluru ₹3,21,23,772; Mumbai ₹2,91,64,027; Gurugram ₹1,70,17,373; Hyderabad ₹1,68,15,853 |
| 3 Night share | 16.89% |
| 4 AOV night / day | ₹475.08 / ₹575.30 |
| 5 On-time night / day | 80.31% / 66.58% |
| 6 Margin per order night / day | -₹21.52 / ₹97.17 |
| 7 Worst night city | Hyderabad (-₹52.14) |
| 8 Night repeat rate | 85.72% |
| 9 Refund rate night / day | 2.72% / 1.81% |
| 10 Duplicates removed | 3,702 |
| 11 UTC rows | 102,224 |
| 12 Night orders per user | Free 0.747, control 0.650, lift 14.85% |
## Experiment (M4)
Randomisation looks sound: group split p = 0.34, city mix p = 0.49, and pre-launch orders and GMV do not differ significantly. Intervals are 95%, using Welch's t-test.

| check | metric | free | control | diff | ci_low | ci_high | lift_pct | p |
| balance | pre_orders | 3.408 | 3.414 | -0.007 | -0.065 | 0.052 | -0.192 | 0.826 |
| balance | pre_gmv | 1961.779 | 1972.911 | -11.131 | -46.188 | 23.926 | -0.564 | 0.534 |
| effect | night conversion | 0.215 | 0.212 | 0.004 | -0.004 | 0.011 | 1.668 | 0.377 |
| effect | night orders per user | 0.747 | 0.65 | 0.097 | 0.067 | 0.126 | 14.855 | 0.0 |
| effect | night CM per user, before store cost | 27.821 | 40.298 | -12.477 | -14.155 | -10.799 | -30.962 | 0.0 |
| effect | all orders per user | 4.201 | 4.071 | 0.129 | 0.064 | 0.195 | 3.173 | 0.0 |
| effect | all CM per user, before store cost | 364.371 | 371.836 | -7.465 | -13.772 | -1.158 | -2.008 | 0.02 |
| effect (order level) | night AOV | 475.536 | 474.543 | 0.993 | -4.189 | 6.175 | 0.209 | 0.707 |
| effect (order level) | night CM per order, before store cost | 37.258 | 61.985 | -24.727 | -25.863 | -23.591 | -39.892 | 0.0 |

Free delivery did not raise conversion significantly. It raised night orders per user, left AOV unchanged and cut margin, including all-day margin per user.

Novelty effect:

| week | free | control | lift_pct | ci_low_pct | ci_high_pct |
| 9.0 | 0.108 | 0.079 | 36.573 | 28.016 | 45.131 |
| 10.0 | 0.1 | 0.079 | 27.188 | 18.898 | 35.478 |
| 11.0 | 0.095 | 0.085 | 12.047 | 4.291 | 19.802 |
| 12.0 | 0.09 | 0.079 | 14.423 | 6.471 | 22.376 |
| 13.0 | 0.088 | 0.08 | 10.191 | 2.313 | 18.068 |
| 14.0 | 0.092 | 0.081 | 12.509 | 4.678 | 20.341 |
| 15.0 | 0.088 | 0.082 | 7.467 | -0.373 | 15.307 |
| 16.0 | 0.084 | 0.084 | -0.029 | -7.498 | 7.44 |

The lift fell from about 37% in week 9 to about 0% in week 16.
## Dashboard (M5)
Streamlit app (app.py). Night store cost is split equally across the orders of each store-night. Filtering to one experiment group gives it only its share of that cost.
## AI judgment (M7)
- AI (Claude) wrote the cleaning SQL, analysis code, dashboard and these documents.
- Checks in the code: no unmapped city, duplicate copies compared field by field, allocated store cost equal to the total store cost.
- Where AI was wrong: its first city mapping missed trailing spaces ("bengaluru ", "hyderabad "). Those rows had no city, so Bengaluru ranked second instead of first and Hyderabad's night margin was wrong. Seeing a blank city in the Q2 output exposed it; the fix was to trim before mapping.
