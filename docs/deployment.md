# Deployment

## Cost and identities

Use an existing Fabric capacity. Never create or resize a capacity for this
estate. The source database must be a **new Azure SQL free-offer** database, with
`useFreeLimit=true` and `freeLimitExhaustionBehavior=AutoPause`. Do not set an
explicit idle-pause timeout: the free offer requires the service default.
Stop if creation cannot retain these properties. Check the free-offer usage
before loading, and close source connections after each operation.

The resource group belongs in the platform’s region. The SQL server uses the
subscription’s existing free-offer region. Entra-only authentication is required.
The firewall permits the setup client and Azure services required by Fabric.
The Azure-services rule spans Azure services, not just this workspace; access
still requires an authorized Entra database identity. Do not add password auth.

DIA uses its existing reader identities. It receives `db_datareader` on the source,
workspace `Viewer`, and semantic-model `Build`. Do not grant a writer or owner
role to a DIA identity. Record grants and revoke those exact memberships during
teardown. Drop only this estate’s resources after removing dependent artifacts.

## Source loading

After Azure sign-in, provide the source server name at runtime:

```powershell
az login
python loader/load.py --data-root D:\cricket-data --server <source-server> --receipt <private-receipt-path>
```

The loader obtains a short-lived Entra access token from the signed-in session.
The token stays in memory. It is not placed in a command argument, file, log or
environment file. Source DDL requires the setup identity; DIA remains a reader.
The People table’s columns follow the downloaded CSV header exactly.

## Notebooks and pipeline

`deploy/notebooks.py` generates notebook definitions from the reviewed Python
sources. Silver includes its parser and explicit field schema; Gold includes the
reviewed SQL projections. It does not fetch executable code from the internet.

Runtime parameters identify the workspace, lakehouses and one saved Fabric
Azure SQL connection. The connection uses a dedicated ingestion service principal
with only `db_datareader` on this estate's source database. Its credential is
stored in the existing key vault and imported into the encrypted Fabric connection.
No credential appears in the pipeline, notebook, public repository or parameters.
The service principal has no workspace role. Rotate its 90-day credential before
expiry and update the saved connection; no signed-in user is needed for a run.

`pipeline/build.py` generates `pl_cricket_daily`. The Bronze preparation notebook
reads the arrival batches already present in its Delta table and returns a bounded
predicate containing only arrival batches whose distinct document count matches
the source batch record. Partial batches are read again on retry. Three Copy activities then read `src.match_document`,
`src.person_register` and `src.load_batch` directly from SQL using the saved
connection. Match documents are restricted to unseen arrival batches and appended. Bronze finish removes repeated file hashes, so retries are
idempotent. The native JSON document is cast to an unparsed string for transport.
The other two reference tables are replaced from the source. Copy adds the load
time and preserves the source batch; it does not parse the match JSON.

The Bronze finish notebook adds descriptions and records counts. Silver then
parses JSON, and Gold follows Silver. The three registered Bronze tables remain
`match_document`, `person_register` and `load_batch`. Native source connection
metadata and Copy destination identifiers are retained for lineage; no same-name
source guess is needed.

This follows the practice estate's saved-connection Copy ingestion pattern.
Its SQL Basic authentication is intentionally replaced with Service Principal
authentication because this source remains Entra-only. Source loading may still
use the owner's short-lived session; daily transfer does not use that session.
The earlier owner-export bridge has been removed from the deployed path.

All Silver and Gold tables and columns receive descriptions through
`notebooks/descriptions.py`. Reader grants follow the active worker's federated
identities, not a legacy delegated session or an older configuration.

Teardown removes this estate's pipeline and saved connection, drops the
`cricket-ingestion` database user, removes its credential from the existing key
vault, and deletes its dedicated application/service principal. Do not remove
shared DIA reader identities or any practice-estate permissions.

## Model and report

Regenerate the reviewed artifacts with:

```powershell
python powerbi/build_model.py
python powerbi/build_report.py
```

The committed semantic model uses TMDL. A deployment client may instead serialize
`build_model.build(endpoint, database)` as TMSL, but must send **one format only**
to Fabric. Endpoint values are runtime configuration; never put a credential or
connection string in the public project. The PBIR project uses a relative model
reference. Deployment resolves it to the created semantic-model item.

After publication, confirm Direct Lake partitions, relationships, measure
definitions, seven pages and slicer interactions. Recompute the independent
raw-file checks against the live model before calling the clean estate valid.
