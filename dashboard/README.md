# Dashboard build specification (Power BI / Looker Studio)

## Data model
Load `outputs/cleaned_delivered_orders.csv` as fact table. Add dimension tables for City, Store, Customer, Date/Week, Hour Band and Experiment Group. Add a separate `store_night_allocation` table so fixed store costs include store-nights with zero orders; do not derive the denominator only from orders.

## Global filters
- City (Bengaluru, Mumbai, Gurugram, Hyderabad)
- Period / hour band (`00–03 Night`, `04–05 Early AM`, `06–23 Day`)
- Week / date range (16-week window)
- Experiment group (Free Delivery / Control)
- Since-launch toggle (default on; cutoff 2026-09-28 00:00 IST)

## KPI cards
Delivered orders, GMV, net GMV, AOV, contribution margin, contribution/order, night share, repeat rate, on-time %, refund rate.

## Pages and visuals
1. **Executive overview:** KPI cards; weekly orders/GMV trend; night vs day mix; city ranking by net GMV and contribution/order.
2. **Unit economics:** contribution waterfall (GMV → discounts → refunds → rider → packaging → night-store fixed cost → contribution); heatmap of city x hour band CM/order; hourly rider cost and order volume; store-night fixed cost reconciliation.
3. **Customer & retention:** night cohort repeat rate, frequency distribution, day-order behaviour of night users with selection caveat.
4. **Experiment:** assignment counts, sample-ratio check, conversion/frequency/AOV/contribution per assigned user, lift with 95% CI, weekly effect trend/novelty chart.
5. **Operations & quality:** on-time %, delivery duration distributions, refunds, cancellations; data-quality counts and UTC/IST audit.

## Drill-down
City → store → date/store-night → order. Include a detail table with order ID, local timestamp, hour, GMV, discounts, refund, rider cost, packaging, allocated store cost, contribution, delivery time and on-time flag. Mask customer PII.

## Publishing checks
Publish as public/no-login read-only link; test in an incognito browser. Confirm all visuals respond to filters, night uses IST, contribution reconciles to the cost sheet, and zero-order store-nights are represented in fixed-cost allocation.

## Important
A static CSV or mock-up is not a live dashboard. Build and publish this in your own Power BI/Looker account; then paste the public URL into the assessment form.
