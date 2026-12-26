# CFO Decision Memo — Zippto Night Owl
**To:** Chief Financial Officer  
**From:** Data Analyst  
**Date:** 26 December 2026  
**Subject:** Whether to scale midnight–4 AM delivery

## Decision
**Do not approve a blanket four-city scale-up or a permanent free-delivery subsidy yet.** Continue a controlled city/store-level pilot only where fully loaded contribution margin per night order is non-negative, or where the CFO explicitly approves a capped, time-bound strategic subsidy. The preliminary demand and service indicators are encouraging, but profitability is not established until the source cost sheet and zero-order store-nights are fully reconciled.

## Evidence currently available (preliminary; not final verified results)
1. **Demand:** the previously shared intermediate analysis reported 29,343 night orders among 173,726 delivered orders since launch, a 16.89% night share. This indicates meaningful demand, but does not by itself prove durable habit.
2. **Service and basket size:** the intermediate figures reported 80.31% night on-time delivery versus 66.58% by day, while night AOV was ₹475.08 versus ₹575.30. Better on-time performance does not compensate automatically for a smaller basket or higher overnight operating cost.
3. **Fee-waiver experiment:** the intermediate readout reported 0.7467 night orders per assigned free-delivery user versus 0.6501 for control (+14.85%). This is descriptive until user-level confidence intervals, randomization checks, conversion, AOV and contribution per assigned user are verified. Incremental orders can still destroy value if subsidy and fulfilment cost exceed incremental contribution.

## Required unit-economics test
For each delivered order calculate: **GMV − customer discounts − refunds − rider cost − packaging cost − allocated night-store operating cost**. Allocate each store's fixed nightly cost across all scheduled store-nights, including nights with zero orders. Report contribution per order and total contribution by hour band and city. Do not recommend expansion based on GMV or order lift alone.

## Risks
- **Cost allocation:** excluding zero-order store-nights understates fixed cost per order.
- **Timezone:** mixed UTC/IST timestamps can move orders across the midnight boundary and change night classification.
- **Experiment validity:** test assignment balance, sample-ratio mismatch, contamination and week-by-week novelty; use assigned-user-level inference.
- **Operational scale:** rider availability, staffing, safety, refunds and service levels may change as volume grows.

## Proposed decision gate
Scale a city/store cohort only when (a) fully loaded night contribution margin is positive for at least four consecutive weeks, (b) incremental contribution per assigned user has a positive lower 95% confidence bound or an explicitly approved subsidy cap, and (c) on-time, cancellation and refund guardrails remain acceptable. Keep the fee waiver randomized until the final treatment-economics readout is complete.

**Status:** Preliminary memo. Replace the figures above with final regenerated outputs before treating this as a financial recommendation.
