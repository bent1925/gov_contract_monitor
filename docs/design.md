# Feasibility is a sequence of gates, not a single similarity score

A profitable contract requires a feasible delivery plan, an eligible bidder, a winning price and working capital, not simply a shared NAICS code. V0 deliberately handles the first-pass triage and scenario economics only.

## Pipeline

1. **Public ingestion** — authorized API or user-downloaded bulk extract; retain notice ID, notice type, agency, source metadata, PSC/NAICS, deadline, location, set-aside and optional description. Do not keep API keys or contact fields. No scraping.
2. **Screen** — explicit contradictions in a configurable profile; score transparent lexical/category matches. Unknowns preserved. There is no "ready to bid" state.
3. **Review** (future) — parse current solicitation packages locally using a controlled document pipeline, record revision and clause/section evidence for each requirement; allow reviewer override. Do not execute embedded content or treat document instructions as code. Some documents won't be machine-readable; some may be restricted, and must not be downloaded outside authorized access.
4. **Evidence** (future) — normalize line-item requirements, quote comparable suppliers, verify source and manufacturer restrictions, fulfillment timetable, acceptance requirements and working capital. Do not contact suppliers automatically.
5. **Economics** — current model consumes explicit assumptions only, shows stress case and required cash. Add timing of milestones and payments, financing cost, failure/return risk, labor opportunity cost, tax and sensitivity analysis. Actual award price is not known at posting; no win probability without calibration.
6. **Evaluation** — label a sample with human reviewers and report confusion matrices, confidence intervals, evidence coverage and errors; benchmark against keyword search.
7. **Daily tracking** — current overlapping lookback + local upsert; future change hashes, last-seen UI, notices superseded/withdrawn/updated, comprehensive reconciliations, alert deduplication and persistent quotas. Do not assume records omitted from a moving window are closed. Bulk extracts and selective authoritative refreshes are better for complete status coverage.

## Compliance notes

An active entity registration is normally needed for direct bids (see [SAM.gov registration](https://sam.gov/entity-registration)). A UEI alone is not the same as registration. Set-asides can impose size/ownership and other requirements; certification codes are not equivalent to enrollment. For goods reselling, review the applicable [FAR nonmanufacturer rule](https://www.acquisition.gov/far/52.219-33), exceptions/waivers, domestic sourcing and any authorized-reseller requirements; for subcontracting, review [FAR limitations on subcontracting](https://www.acquisition.gov/far/52.219-14) and solicitation-specific provisions. These rules are not encoded as a legal decision engine and must be checked against the current solicitation and applicable regulations. Do not assume passing all work to another company is permissible.

Official GSA [public Opportunities API docs](https://open.gsa.gov/api/get-opportunities-public-api/) specify required dates, pagination and API key. [SAM.gov terms](https://sam.gov/about/terms-of-use) govern use. No authenticated scraping or automated account login. Keep key private and respect quota. For broad ingestion, use authorized public extracts published in [Data Services](https://sam.gov/data-services).

## Known limitations

- No live API smoke test yet; a public SAM API key and network access are required. GSA documentation uses multiple endpoint paths for search/description; mocks verify contract shape, not current service deployment.
- Day/time parsing assumes UTC for timestamps without zone; exact local deadline must be confirmed. No sophisticated negotiation, solicitation amendments, document OCR, contract pricing lookup, supplier integration, guarantee of lawful access or actual win/loss outcomes.
- Broad heuristics can miss risks and misread quoted/negated requirements. Review all documents and official requirements.
- Limited fields and scenario math are intentional; missing costs are not imputed. No actual financial recommendation.
