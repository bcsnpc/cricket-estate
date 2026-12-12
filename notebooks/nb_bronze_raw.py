# Fabric notebook source. Prepare arrival-batch predicate or annotate copied rows.
workspace_id = ''
bronze_id = ''
phase = 'prepare'

# CELL
import json
from notebookutils import notebook
from pyspark.sql import functions as F
from delta.tables import DeltaTable

assert workspace_id and bronze_id and phase in ('prepare','finish')
root='abfss://'+workspace_id+'@onelake.dfs.fabric.microsoft.com/'+bronze_id+'/'
target=root+'Tables/match_document'
if phase=='prepare':
    known=[]
    if DeltaTable.isDeltaTable(spark,target):
        counts=spark.read.format('delta').load(target).groupBy('load_batch_id').agg(F.countDistinct('file_sha256').alias('actual'))
        expected=spark.read.format('delta').load(root+'Tables/load_batch').select('load_batch_id','file_count')
        known=sorted(str(r[0]) for r in counts.join(expected,'load_batch_id').filter(F.col('actual')==F.col('file_count')).select('load_batch_id').collect())
    assert len(known)<=10000 and all(all(c.isalnum() or c=='-' for c in v) for v in known)
    predicate='load_batch_id NOT IN ('+','.join("'"+v+"'" for v in known)+')' if known else '1=1'
    notebook.exit(json.dumps({'predicate':predicate}))
else:
    documents=spark.read.format('delta').load(target)
    if documents.count()!=documents.select('file_sha256').distinct().count():
        clean=documents.dropDuplicates(['file_sha256']).localCheckpoint(eager=True)
        clean.write.format('delta').mode('overwrite').option('overwriteSchema','true').save(target)
    for name in ('match_document','person_register','load_batch'):
        annotate(spark,root+'Tables/'+name,name)
    record_counts(spark,root,('match_document','person_register','load_batch'),'bronze')
    print('Bronze SQL copies reconciled and described.')
