# Validation record

## Verified source checks

Observed 12 December 2026. No DIA investigation or AI call was used.

| Check | Result |
| --- | --- |
| IPL JSON files | 1,243 |
| Men’s T20 international JSON files | 3,672 |
| Source native JSON documents | 4,915; equals the file count |
| Historical arrival batch | 4,892 documents |
| Recent arrival batch | 23 documents; 12 November–11 December 2026 data dates |
| Arrival order | Recent batch received later than the historical batch |
| Normalized JSON round trips | 20 randomly sampled source documents matched their files |
| `JSON_VALUE` | Returned expected male / T20 metadata |
| `OPENJSON` | Expanded innings, overs and deliveries successfully |
| Idempotent reload | Inserted zero documents; both original batch timestamps retained |
| Source transfer | All exported files re-read from OneLake and SHA-256 verified |
| SQL free offer | `useFreeLimit=true`, exhaustion behaviour `AutoPause` verified |

File hashes compare the original downloaded bytes. Native `json` uses a binary
representation, so round-trip checks compare normalized JSON values rather than
whitespace or property order. Source file hashes remain on each stored row.

## Local preflight

All released files parsed without unresolved person names or duplicate delivery
keys. The initial clean preflight found 4,915 matches, 9,869 innings and 1,121,457
deliveries. The scorecard edge-case tests cover illegal balls, byes, non-boundary
runs, non-striker dismissals, retired-not-out and unusual dismissal attribution.

`validation/raw_metrics.py` reads raw documents independently of the Silver
parser and Gold queries. It calculates 20 checks: season matches, runs, sixes and
legal balls; three players’ runs, balls faced and strike rates; two bowlers’ runs
conceded and economy; and one canonical venue’s first-innings average.
`validation/compare_local.py` compares those with the local clean star. The final
rebuild, including the edge-case rule corrections, passed all 20 checks. The
star contains 78,716 batting appearances, 58,244 bowling innings and 4,915 matches.
The additional batting appearances include non-strikers who never faced a ball.

Microsoft's TOM library parsed the generated TMDL successfully. All 98 generated
PBIR schema-bearing files passed Microsoft's published schemas. The supported
Desktop `syncGroup` extension is absent from the published visual schema; its
group-to-field consistency is tested separately. Eight offline artifact and
scorecard tests passed. Actual rendered interactions are not yet verified.

## Clean cloud validation

The three-stage Fabric pipeline completed on the existing capacity. Gold's
updated penalty handling also completed. Silver contains 4,915 matches, 9,869
innings and 1,121,457 deliveries. Gold contains the same delivery and match counts,
78,716 batting appearances and 58,244 bowling innings. Silver has 14 tables and
Gold has 11; all audited fields have descriptions.

The published Direct Lake model has 11 tables and 40 described measures. All 20
independent raw-file calculations matched its live DAX results, within a numeric
tolerance of 1e-8. The seven-page report is published against that model.

SQL endpoint metadata was explicitly refreshed after the Delta tables were
created. Before that refresh, DAX reported a missing table; the subsequent
checks above passed. This was deployment sequencing, not a transformation rule.

## Not yet verified

The report overview has rendered successfully. Full page interactions and final
portal promotion are checked separately. The code-only native metadata scan is
complete, and all three worker-identity gateway probes passed (source JSON, Silver
SQL and model DAX), without an AI call. Bronze's independent retry/audit also passed: 4,915 documents, 19,053 register
rows and two load batches; no duplicate documents were introduced. No DIA investigation has been run.


## Unattended source transfer

The saved Fabric SQL connection passed its encrypted connection test using a
dedicated service principal. Only db_datareader is assigned on the source.
The pipeline then completed three SQL Copy activities, Bronze, Silver and Gold.
Gold succeeded after a transient retry on the existing capacity. There is no
owner export or interactive sign-in in this execution path. Bronze retained the
original two arrival batches without adding duplicate documents.
