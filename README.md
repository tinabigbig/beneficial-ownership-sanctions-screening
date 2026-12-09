# Beneficial Ownership & Sanctions Screening

A personal, non-commercial KYB investigation prototype for tracing **reported control** and prioritizing potential sanctions matches for human review. Python, RapidFuzz and reproducible tests. No paid services, cloud accounts or API keys required. No production use or adverse account actions.

## What is verified

- 23 automated tests passed locally, including synthetic ZIP/CSV ingestion, partial dates, name aliases, transliteration, foreign-jurisdiction collisions, cycles, missing links, path limits, and shared-address signals.
- 28 fictional labelled screening queries (14 matches and 14 nonmatches) evaluated at five thresholds against six fictional targets. The report is `outputs/demo_report.json`.
- Six fictional company roots tested for reported control tracing. No real-world sanctions designation is represented by the fixtures.
- **Public-data execution pending.** The development environment could not resolve the external download hosts. The import adapters are tested with representative synthetic records; live schemas, actual data quality, runtime, coverage, and real-world accuracy remain unverified.

## Run the verified demo

Python 3.10+; from this directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python screening.py demo
```

## Run a bounded public-data sample

1. Download one of the smaller daily PSC snapshot ZIPs from [Companies House PSC](https://download.companieshouse.gov.uk/en_pscdata.html). Save it as `data/psc.zip`. Do not extract it. For better coverage, pass multiple files from the **same** snapshot (or the whole snapshot); repeated scans may be slow. One shard is adequate to exercise the prototype, not to claim complete ownership resolution.
2. Download the [Canadian Consolidated Autonomous Sanctions List CSV via OpenSanctions](https://data.opensanctions.org/datasets/latest/ca_dfatd_sema_sanctions/targets.simple.csv) (see [dataset profile](https://www.opensanctions.org/datasets/ca_dfatd_sema_sanctions/)). Save as `data/sanctions.csv`. For a broader and slower screening run use the [consolidated sanctions dataset](https://www.opensanctions.org/datasets/sanctions/), not the default mix of PEPs, watchlists and sanctions. Check licence and current snapshot dates. OpenSanctions data is free for non-commercial use; commercial use requires a licence. Do not redistribute source data.
3. Optional: download one basic company data ZIP from [Companies House free company data](https://download.companieshouse.gov.uk/en_output.html) as `data/companies.zip` for shared registered address and recent incorporation signals. Coverage is limited to the files actually supplied.
4. Run (replace YYYY-MM-DD with the PSC snapshot date):

```bash
python screening.py public --psc data/psc.zip --sanctions data/sanctions.csv --as-of YYYY-MM-DD --roots 20 --depth 3
```

With the optional company file, append `--companies data/companies.zip`. Read `outputs/public_summary.json` for input hashes, actual root/target counts, terminal statuses, screening-path counts, and review candidates. The date is supplied by you, not inferred from a file; record sanctions and company snapshot dates separately if they differ. Never publish identifiable source records or candidate details. The command screens reported natural-person PSCs only, not corporate entities. It does not prove anyone is sanctioned or cleared. No live accuracy measure is possible without independently labelled matches and nonmatches.

## Design

- Stream PSC JSONL from ZIP; ignore ceased records. Select first N distinct company roots with resolvable UK corporate PSC relationships (not random). Follow exact UK company identifiers, never corporate name joins. A missing or ambiguous jurisdiction is unresolved. Preserve disclosed control bands instead of multiplying approximate ownership percentages. Report cycles, missing records, protected/unknown records and depth/path limits separately. Different paths to the same person are counted as paths, not unique people. A partial graph is not a completed UBO investigation.
- Normalize Unicode/transliterate names and remove common titles, compare full names and token order against primary names and aliases; use birth-date precision that is actually available. Score is a heuristic ranking, not a probability. Date conflicts lower rank but do not independently clear a case. Missing DOB is not negative evidence. The initial 85 threshold is illustrative and not certified. All candidate decisions require review; a no-candidate result is not a clearance.
- Use registered office address counts in the supplied company file and incorporation age as optional triage signals. A shared registered office is often legitimate; neither signal proves a shell company. Nominee directors cannot be reliably inferred from PSC data and are explicitly out of scope. The project does not infer beneficial ownership from name or address alone.
- For small educational samples the matcher exhaustively compares reported persons with supplied person targets. It is not designed for production-scale latency. Multi-pass graph loading can be slow for full bulk snapshots.

## Evidence

See [review playbook](docs/REVIEW_PLAYBOOK.md) and [synthetic evaluation report](outputs/demo_report.json). Results are from deliberately constructed fixtures, not representative performance estimates. Keep the test cases and outputs distinguishable from any subsequent public-data run.

## Sources

- [Companies House data products](https://www.gov.uk/guidance/companies-house-data-products)
- [PSC guidance](https://www.gov.uk/guidance/people-with-significant-control-pscs)
- [Companies House PSC schema](https://developer-specs.company-information.service.gov.uk/companies-house-public-data-api/resources/list?v=latest)
- [PSC JSONL format example](https://chguide.co.uk/bulk-data/psc)
- [OpenSanctions simplified CSV dictionary](https://www.opensanctions.org/docs/bulk/csv/)
- [OpenSanctions bulk data and licensing](https://www.opensanctions.org/docs/bulk/)
