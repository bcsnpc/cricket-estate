# Cricket estate

A public-data investigation estate built from Cricsheet’s men’s IPL and men’s
T20 international releases. It retains the match JSON at the source and Bronze
layers so a report number can be traced back to its original deliveries.

```
Cricsheet JSON → Azure SQL native json → Bronze raw documents
    → Silver scorecards → Gold star → Direct Lake → Cricket Analytics report
```

## Current build status

The source has 4,915 documents in two arrival batches (4,892 and 23).
Source counts and 20 sampled normalized JSON round trips passed. The three-stage
cloud pipeline completed on the existing capacity. The initial qualification
matched all 20 independent raw-file calculations against the published model.
The Direct Lake model has 11 tables and 40 measures; the seven-page report is
published. See docs/validation.md for the validation boundary and counts.

Unattended source ingestion completed successfully through a saved Fabric SQL
connection. All three source Copy activities and Bronze, Silver and Gold
completed without an interactive session. The DIA worker has read-only source/workspace access and model Build permission.
Its source JSON, Silver SQL and model DAX gateway probes passed using the worker
identity and the installed gateway. All seven report pages were opened and rendered
without visual errors. The staged portal passed authenticated access and saved-answer checks, then was
promoted. The main portal and both channel service identities list the estate;
saved answers render and anonymous access is rejected. Cricket uses the same
per-ticket limits as the practice estate. The prior revision remains the rollback
point. This qualifies normal diagnostic use; a separate formal scoring certificate
has not been established. No DIA investigations or AI calls have
been run.

## Repository layout

| Folder | Purpose |
| --- | --- |
| `loader/` | Download releases outside git and load whole source documents with in-memory Entra authentication. |
| `schema/` | Source DDL and described Silver/Gold field inventories. |
| `notebooks/` | Bronze ingestion, Silver JSON parsing, Gold star projections and field descriptions. |
| `pipeline/` | Bronze → Silver → Gold notebook dependencies. |
| `powerbi/` | Generated PBIP/TMDL model, PBIR report and their generators. |
| `validation/` | Full-data parsing preflight and an independent raw scorecard calculator. |
| `tests/` | Offline scorecard-rule checks. |
| `data/SOURCE.md` | Release dates, file counts and SHA-256 hashes; no raw data. |

The report has seven pages: Season overview, Batting, Bowling, Phases, Teams and
head-to-head, Venues and toss, and Player profile. Measures have business-rule
descriptions and display folders. Slicers share groups across relevant pages.
Deployment must supply the Gold endpoint parameters; no credential is in PBIP.
The pipeline now reads Azure SQL through a saved, encrypted Fabric connection
using a dedicated read-only ingestion identity. Its three Copy activities copy
unchanged rows directly into Bronze. An arrival-batch predicate and file-hash
deduplication keep match ingestion incremental before Silver and Gold run.
No owner export or interactive sign-in is part of a pipeline execution. The
first unattended execution completed successfully.

## Running the local preflight

Use Python 3.11 or later. Source loading uses Windows .NET through pythonnet.
Run from the repository root:

```powershell
python -m pip install -r loader/requirements.txt
python loader/download.py --data-root D:\cricket-data
python validation/profile.py --data-root D:\cricket-data
python validation/local_star.py --data-root D:\cricket-data
python validation/raw_metrics.py --data-root D:\cricket-data --output D:\cricket-data\raw-metrics.json
python validation/compare_local.py --data-root D:\cricket-data
python -m unittest discover -s tests -v
```

Raw JSON, CSV, ZIP files and local databases stay outside git. See
`docs/source-fields.md`, `docs/rules.md`, `docs/validation.md` and
`docs/deployment.md` for the field contract, rules, evidence status and setup.

## Attribution and licence

Data: **Cricsheet**, https://cricsheet.org/.

The JSON match data is licensed under the **Open Data Commons Attribution
License 1.0**. The People and Venue registers use the same **Open Data Commons
Attribution License 1.0**. This is the JSON release; the separate licence for
Cricsheet XML data does not apply to these downloads.

- Match-data licence statement: https://cricsheet.org/licensing/.
- Register licence statement: https://cricsheet.org/register/.
- Licence text: https://opendatacommons.org/licenses/by/1-0/.

Source attribution is also included in the report footer. Processing and
normalisation are performed by this estate; Cricsheet does not endorse its
calculations. The source release hashes and dates are in `data/SOURCE.md`.
