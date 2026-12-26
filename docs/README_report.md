# Zippto Night Owl — Final Analysis Report (completion template)

## Executive summary
**Decision:** Conditional / city-level pilot; no blanket scale-up pending fully loaded margin validation. See CFO memo.

## Scope and metric rules
Night is 00:00–04:00 IST. Since launch is 28 September 2026 00:00 IST onward. Use deduplicated, cleaned, delivered orders only. GMV excludes neither discounts nor refunds; net GMV = GMV − refunds. Contribution = GMV − discounts − refunds − rider cost − packaging − allocated night-store fixed cost.

## Data quality (M1)
Populate this table directly from `outputs/quality_report.json` after rerunning the pipeline.

| Issue | Raw rows / values | Fix | Rows affected | Validation |
|---|---:|---|---:|---|
| Duplicate order IDs | TBD | Keep one canonical order row; preserve refund ledger | TBD | Unique order IDs after cleaning |
| City spelling/whitespace | TBD | Trim and map documented aliases | TBD | Four canonical city values |
| UTC + IST mixed timestamps | TBD | Respect explicit timezone; convert to IST; document naive timestamp assumption | TBD | Spot-check boundary examples |
| Negative refund rows | TBD | Map to refund value on original order; exclude refund ledger row from order count | TBD | Refund totals reconcile |
| Test/dummy orders | TBD | Exclude using explicit test flag/status/rule | TBD | No test records in delivered base |
| Invalid/missing timestamps | TBD | Quarantine; do not classify as day/night | TBD | Parse-error count reported |

## Twelve business questions (M3)
Replace the placeholders with `outputs/answer_table.csv` after the pipeline is verified.

| # | Business question | Answer | SQL |
|---:|---|---|---|
| 1 | Cleaned delivered orders, all 16 weeks | 316,981 (previously reported; verify) | Q01 |
| 2 | Net GMV by city since launch, ranked | Re-run required | Q02 |
| 3 | Night share since launch | 16.89% (previously reported; verify) | Q03 |
| 4 | AOV night/day | ₹475.08 / ₹575.30 (previously reported; verify) | Q04 |
| 5 | On-time % night/day | 80.31% / 66.58% (previously reported; verify) | Q05 |
| 6 | CM/order night/day | Re-run required; all cost inputs and zero-order store-nights must be included | Q06 |
| 7 | City with most negative night CM/order | Re-run required | Q07 |
| 8 | Night repeat rate | Re-run required | Q08 |
| 9 | Refund rate night/day | Re-run required | Q09 |
| 10 | Duplicate rows removed | Re-run required; prior count unavailable in this report context | Q10 |
| 11 | Raw timestamp rows in UTC | Re-run required using source timezone metadata | Q11 |
| 12 | Night orders per assigned user; free vs control; lift | 0.7467 vs 0.6501; +14.85% preliminary (verify + infer) | Q12 |

## Unit economics (M2)
Include a chart/table by hour band (`00–03`, `04–05`, `06–23`) and city with delivered orders, GMV, discounts, refunds, net revenue, rider cost, packaging, allocated store fixed cost, total contribution and CM/order. Store-night allocation denominator must include store-nights with zero orders. Explicitly reconcile total store costs to the source cost sheet.

## Experiment readout (M4)
Use assigned users as the analysis unit (intent-to-treat). Report:
- Pre-treatment balance by city, historical order frequency and customer cohort.
- Sample ratio mismatch / assignment counts.
- Conversion = share of assigned users with at least one post-launch night order.
- Frequency = night orders per assigned user; include zero-order assigned users.
- AOV among delivered night orders; clearly identify this as conditional/descriptive, not an ITT outcome.
- Contribution per assigned user and per incremental night order.
- Difference, relative lift, 95% CI and p-value using user-level inference (bootstrap by user or robust/Welch methods; do not use order-level IID errors).
- Weekly treatment effects to test novelty decay; compare early vs later weeks.

## Dashboard (M5)
See `../dashboard/README.md` for model and required visuals.

## CFO memo (M6)
See `CFO_memo.md`. Refresh after final data validation.

## AI judgment (M7)
See `AI_judgment.md`. Keep the AI disclosure specific to the tasks actually performed and the human checks.

## Bonus
Run the user-level day-order comparison for customers with at least one night order (with matched/overall controls and clear selection caveat). Generate a four-week night-demand forecast using weekly counts with backtesting and prediction intervals; compare seasonal-naive and simple trend/ETS baselines.
