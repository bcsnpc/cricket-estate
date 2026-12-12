# Fabric notebook source. Definitions are injected by the deployment generator.
workspace_id = ''
bronze_id = ''
silver_id = ''

# CELL
import json
from pyspark import StorageLevel
from pyspark.sql import types as T,functions as F

assert workspace_id and bronze_id and silver_id
base='abfss://'+workspace_id+'@onelake.dfs.fabric.microsoft.com/'
bronze=base+bronze_id+'/Tables/'
silver=base+silver_id+'/Tables/'
def register(name):
    return [row.asDict() for row in spark.read.option('header',True).option('encoding','UTF-8').csv(base+bronze_id+'/Files/register/'+name+'.csv').collect()]
venue_rows={r['identifier']:r for r in register('venues')}
venue_aliases={r['name'].strip().casefold():venue_rows[r['identifier']] for r in register('venue_names')}
venue_aliases.update({r['name'].strip().casefold():r for r in venue_rows.values()})
people={r['identifier']:r['unique_name'] for r in spark.read.format('delta').load(bronze+'person_register').collect()}
aliases_bc=spark.sparkContext.broadcast(venue_aliases);people_bc=spark.sparkContext.broadcast(people)

def parse_partition(rows):
    for row in rows:
        result=parse_document(row.asDict(),aliases_bc.value,people_bc.value)
        for name,items in result.items():
            for item in items:yield name,json.dumps(item,ensure_ascii=False)

parsed=spark.read.format('delta').load(bronze+'match_document').rdd.mapPartitions(parse_partition).persist(StorageLevel.DISK_ONLY)
latest_batch=spark.read.format('delta').load(bronze+'load_batch').orderBy(F.desc('received_at')).first()['load_batch_id']
match_columns=SILVER_COLUMNS['matches']
match_schema=T.StructType([T.StructField(name,T.StringType() if kind=='string' else T.LongType() if kind=='long' else T.DoubleType() if kind=='double' else T.BooleanType(),True) for name,kind in match_columns.items()])
recent_ids=(spark.read.schema(match_schema).json(parsed.filter(lambda pair:pair[0]=='matches').map(lambda pair:pair[1]))
            .filter(F.col('source_batch')==latest_batch).orderBy(F.desc('match_date'),F.desc('match_id')).limit(3).select('match_id').cache())

types={'string':T.StringType(),'long':T.LongType(),'double':T.DoubleType(),'boolean':T.BooleanType()}
for table,columns in SILVER_COLUMNS.items():
    schema=T.StructType([T.StructField(name,types[kind],True) for name,kind in columns.items()])
    frame=spark.read.schema(schema).json(parsed.filter(lambda pair:pair[0]==table).map(lambda pair:pair[1]))
    if table in ('matches','innings','deliveries'):
        frame=frame.unionByName(frame.join(recent_ids,'match_id','inner').select(*frame.columns))
    described(frame).write.format('delta').mode('overwrite').option('overwriteSchema','true').save(silver+table)
    annotate(spark,silver+table,table)
parsed.unpersist()
print('Silver parsing and source-path preservation complete.')
record_counts(spark,base+silver_id+'/',SILVER_COLUMNS,'silver')
