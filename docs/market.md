# Existing market and differentiation
Research snapshot: December 26, 2026. Vendor descriptions are their own claims; products were not purchased or performance-tested.

## Existing product overlap

| Tool | Advertised functionality | Overlap |
|---|---|---|
| [SAM.gov](https://sam.gov/opportunities) | Free search, saved searches, notice following | Basic alerts are already commodity functionality |
| [GovTribe](https://govtribe.com/features/find-opportunities) | Search and AI fit/gap analysis, bid/no-bid briefs, competitor intelligence | Strong overlap in screening |
| [GovConAgent](https://www.govconagent.com/) | Scoring against company profile, bid/no-bid briefs, compliance matrices | Direct overlap in automated fit |
| [Retryvr](https://www.retryvr.com/) | SAM.gov/DIBBS, AI supplier outreach and quote retrieval, margin analysis | Direct overlap in product fulfillment economics |
| [Allegia](https://allegia.ai/) | Set-aside discovery, matching subcontractors, returned quotes | Direct overlap in service fulfillment |
| [DeployReady](https://www.deploy-ready.com/) | Eligibility checks, historical award prices, inventory, cost and margin analysis | Strong overlap in feasibility |
| [BidFlow](https://www.bidflowhq.com/) | Catalog-to-contract matching, pricing intelligence, compliance | Strong overlap for goods suppliers |

## Hypothesis, not established gap

Instead of generic opportunity matching, display an independently reproducible landscape of approachable contracts for a hypothetical entrant with no federal past performance, bounded capital, and specified abilities. The interesting question is which opportunities are accessible *at all*, what inputs are missing, and what fraction survives diligence. A small open-source research tool can be useful even if a commercial business is not justified.

Do not conflate sophistication of UI or existence of an AI score with empirical accuracy. Testing vendors or interviewing first-time contractors would be necessary to establish an actual unmet need. It is not clear the market supports another general-purpose paid product.

## Next research steps

1. Obtain authorized public SAM data and label a stratified sample of live supplies solicitations. Compare reviewer judgments to simple filters, a PSC baseline, and any semantic model.
2. Identify real obligations and evidence: item quantities/SKUs, condition, delivery schedule, shipping, required manufacturer/authorization, set-aside, proposal format, payment terms and legal clauses; return each requirement with source text/page. Unknowns are never automatic passes.
3. Seek genuine, comparable supplier quotes including freight and lead time, and review ability to meet all requirements. Estimate ranges, not invented point prices.
4. Join historical awards (official [USAspending API](https://api.usaspending.gov/docs/endpoints) and [SAM.gov awards](https://sam.gov/contract-awards)) by solicitation/award identifiers where available; compare only like-for-like. Outcomes for posted notices do not show rejected bids, all costs or unobserved entrants. Selection and censoring matter.
5. Pre-register a labeled assessment protocol and compare screening precision, recall, calibration (if probabilistic), percent unpriceable, and reviewer time. Publish anonymized aggregate metrics and failure modes; avoid reposting notices/contacts unnecessarily. No automated bids.

## A few real notice spot-checks (public search results)

These are manually reviewed examples from December 2026, not a live feed or a representative sample. They illustrate why counting category matches or checking the “Active” badge is insufficient. No supplier quotes or profit estimates were obtained. Revisit SAM.gov for the latest action.

| Public notice | What it suggests |
|---|---|
| [NASA cleaning supplies / wipes, 80NSSC27949809Q-1](https://sam.gov/workspace/contract/opp/d87fa138e1134d04af0c5c8bdf6ab175/view) | Looks like ordinary retail goods, but requires specified brands, reseller authorization and manufacturer pricing proof; total small business set-aside. Published Dec 22, due Dec 24, 2026. A simple procurement arbitrage assumption would be unsafe. |
| [U.S. Embassy Kingston printer toner, PR16444861](https://sam.gov/workspace/contract/opp/3b700ab5eefe4720b575030734dbb7c9/view) | Unrestricted office supply purchase, but new genuine HP toner and staged delivery to Jamaica; Dec 28, 2026 deadline. A domestic-only, five-day preparation profile would exclude it. |
| [Southwestern Division janitorial MATOC, W912QR27RA003](https://sam.gov/opp/0f2b7214fc644949ae8baf5ac495a205/view) | Janitorial *services*, not supply resale; covers multiple recruiting stations in four states, total small business set-aside, Jan 5, 2027 deadline shown in indexed notice. Scope and performance model matter. |

In all three cases the actual notice and amendments, not our summaries, govern.
