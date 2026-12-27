# SAM.gov opportunity screen

A small, open, local-first research prototype for finding federal procurement notices that a first-time entrant could *plausibly investigate*, rather than selling conventional contract alerts or automatically bidding.

## Why?

Most bid-discovery products start with an established contractor's business profile. This prototype starts with a hypothetical entrant's capabilities, time, geographic reach and available working capital. It is deliberately evidence-first: matching a title is not the same as being eligible, fulfillment is not the same as winning, and award value is not profit.

This is **not a novel product category**. Commercial platforms already do bid matching, eligibility analysis, supplier sourcing, and pricing. See [market research and proposed differentiation](docs/market.md).

## Run without credentials

Requirements: Python 3.10+ (standard library only). Run from repository root.

    python -m samgov demo
    python -m unittest discover -s tests -v

Open `out/demo/report.html` in a browser. A generated example is also included as [docs/demo.html](docs/demo.html); download and open it locally to use the filters. It contains searchable notice cards with reasons, exclusions, uncertainty, and price scenarios. CSV and JSON outputs are available in the same directory.

**The demo is entirely synthetic** (seven fictional notices, hypothetical company, invented price scenarios). It does not identify any actual open opportunity. The default profile selects ordinary office and janitorial supplies for a hypothetical newcomer; it is not the user's business, finances, qualifications or preferences.

## Run against real public data

### Option A: official extract (no API calls)

Download the authorized public Contract Opportunities data extract via [SAM.gov Data Services](https://sam.gov/data-services/Contract%20Opportunities). Do not automate the website UI.

    python -m samgov import path/to/public-notices.csv
    python -m samgov report --profile examples/profile.json

JSON lists of notices and the API's opportunitiesData envelope are also accepted. The CSV importer handles common SAM export headers (NoticeId, Title, ResponseDate, SetASideCode, NAICSCode, ClassificationCode, PopState, Active, Description). Export schemas/encodings may change. Verify import totals and a sample manually.

### Option B: GSA public Opportunities API

Obtain your personal public API key in account details on SAM.gov. Before fetching real notices, follow the [one-request connection check](docs/connection_check.md). Keep it in your shell environment or secret manager; do not paste it in a public repository, log, or command line argument.

    export SAM_API_KEY='REPLACE_LOCALLY'
    python -m samgov refresh --days 3 --budget 10
    python -m samgov report --profile examples/profile.json

Optional description enrichment uses the same API call budget, and only queries the official public description endpoint for leading candidates:

    python -m samgov refresh --days 3 --budget 10 --describe 3

The API documents date-window queries, up to 1,000 records per page, zero-based page-index pagination, and role-dependent request limits. The default 10 is a **per invocation cap**, not an assertion about your authorized daily quota. Account for all runs; a broad window can exhaust the budget. Narrow dates and retry later if needed. No automatic retries or fallback scraping. This client was tested with mocked responses, not a live key.

SAM.gov's [terms](https://sam.gov/about/terms-of-use) prohibit scraping/automated data gathering outside permitted channels. Use only authorized public APIs and extracts; do not ingest restricted material. We omit dedicated contact fields and never store response URLs containing API keys. Descriptions may nevertheless contain personal data; keep caches/reports local and audit before sharing.

### Configure, screen, and schedule

1. Copy `examples/profile.json` to `local/profile.json`. Change categories, location, preparation time and working capital; confirm set-aside credentials only after checking official rules and size standard for the solicitation. Set registered to true only if you have the appropriate active SAM registration.
2. Run the report with the new profile. Inspect the original notice and every amendment and attachment.
3. Set up a recurring local scheduler (example below) **only after verifying API access and quota**. This repo does not start jobs automatically.

    cd /absolute/path/to/gov_contract_monitor
    # Have your scheduler inject SAM_API_KEY securely.
    python -m samgov refresh --days 3 --budget 10 && python -m samgov report --profile local/profile.json

A daily rolling window overlaps recent postings and upserts notice IDs in local SQLite. It is not an exhaustive live tender database: older notice amendments, cancellations and status changes may be missed; use periodic full authorized extracts and always check SAM.gov. No automatic bid submissions, supplier emails or duplicate outreach.

## Method

- **Exclude:** incompatible notice type, past/too-short deadline, explicit inactive status, unconfirmed set-aside code, unsupported geography, out-of-scope category, controlled-goods cue, or a user-supplied stressed cash scenario over the configured ceiling.
- **Review:** scope missing, weak category signal, risk cues (certification, experience, manufacturer/origin, sole-source, security, subcontracting); or stress-case economics negative.
- **Shortlist:** strong category/time signals and no identified blocker. This is only a research lead, not a confirmed qualification. Missing facts and unknown eligibility remain visible. A new entrant without registration is not presumed eligible.
- **Priority points:** 20 sufficient response time + 10 profile-confirmed set-aside + 30 preferred PSC + 20 preferred NAICS + up to 30 keyword matches, capped at 100. Not a probability, audited score, or trained model.

The regular expressions are only textual cues: negation, context and actual clause applicability require human review. A description URL is not treated as content. Attachments are detected, not parsed. The prototype cannot certify eligibility, supplier availability, delivery feasibility, competition, or costs.

### Economics

Create a private JSON file mapping notice IDs to the fields in `examples/costs.json`: quantity, unit_cost, shipping, labor, other, bid_price, bid_cost, and a source note for the assumptions/quotes. The price is total proposed bid, not the unit price. Include insurance, freight, returns, tax if applicable, financing, overhead and contingencies in the cost inputs; use realistic verified quotes, quantity and lead time.

    python -m samgov report --profile local/profile.json --costs local/costs.json

For an illustrative fully up-front cash scenario:

- Delivery cost = quantity × unit cost + shipping + labor + other.
- Cash bound = delivery cost + proposal cost; stress case raises delivery cost by configured stress_rate (15% in demo).
- Profit **if awarded** = bid price − delivery cost − proposal cost.
- Loss if not awarded = proposal cost.
- Break-even win probability = proposal cost / (bid price − delivery cost), when winning can break even. This is a threshold, **not an estimated probability**.

These are scenario calculations, not quotes, guaranteed margins, forecasts, or cash-flow schedules. No pricing input means UNPRICED; no claim of profitability. Award prices (if later integrated) need quantity, contract duration, scope and adjustment normalization; aggregate obligated dollars are not unit prices. See [design notes](docs/design.md).

## Public research dashboard

See [public monitor and Render deployment](docs/public_monitor.md). The static app reads a sanitized daily public snapshot generated by GitHub Actions; the API key stays in the owner-controlled secret.

## Project layout

- `samgov/api.py`: official public API client, request budget, safe errors, no redirects
- `samgov/model.py`: normalize CSV/JSON and notice metadata
- `samgov/store.py`: local SQLite upsert cache
- `samgov/screen.py`: explainable screens and scenario economics
- `samgov/report.py`: local HTML/CSV/JSON report
- `examples/`: synthetic fixtures
- `tests/`: offline unit and end-to-end tests

Unofficial project; not affiliated with GSA. It provides research aids only. Verify real solicitation requirements and obtain professional guidance as appropriate. Never bid or represent qualifications that you cannot meet.
