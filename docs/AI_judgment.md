# AI Use & Judgment Statement — Zippto Night Owl

## Where AI helped
Generative AI was used to scaffold the analysis workflow, draft SQL for the twelve business questions, suggest data-quality checks for duplicate orders, mixed UTC/IST timestamps and negative refund rows, structure the contribution-margin waterfall, and prepare the Streamlit dashboard, CFO memo and documentation. AI also helped identify that the fee-waiver experiment should be analysed at assigned-user level (intent-to-treat), rather than treating individual orders as independent randomized observations.

## How outputs were checked
- Business definitions were mapped to the brief: night means 00:00–03:59 IST and launch starts at 28 September 2026 00:00 IST.
- Data cleaning is implemented as code with explicit row counts and a quality report, rather than relying on AI-generated narrative.
- Contribution margin is only decision-ready after confirming discounts, refunds, rider cost, packaging cost and fixed store-night cost allocation, including store-nights with zero orders.
- Experiment claims must be checked using assigned-user-level outcomes, randomization balance, sample-ratio checks, confidence intervals and week-by-week treatment effects.
- The dashboard reads the pipeline's cleaned output and exposes filters and row-level drill-down. It does not manufacture missing metrics.

## One place AI can be wrong
AI can misinterpret naive timestamps, timezone offsets, refund-ledger rows or the grain of fixed store costs. For example, assuming a naive timestamp is IST without checking the data dictionary could move an order across the midnight boundary. Similarly, allocating fixed night-store cost only across active store-nights would omit zero-order nights and overstate profitability. These assumptions require human validation against source documentation and the cost sheet.

## Human responsibility and limitations
AI-assisted code and text are drafts, not evidence. The analyst is responsible for schema mapping, reconciliation, statistical assumptions, checking every reported figure against regenerated outputs and making the final business recommendation. Previously shared intermediate metrics are labelled preliminary until the source ZIP is processed end-to-end. No statistical significance or causal claim should be asserted without the final experiment output.
