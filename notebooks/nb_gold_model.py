# Fabric notebook source. Gold projections are injected by the generator.
workspace_id = ''
silver_id = ''
gold_id = ''

# CELL
assert workspace_id and silver_id and gold_id
from pyspark.sql import functions as F
venue_keys={'M Chinnaswamy Stadium, Bangalore':'chinnaswamy-bangalore'}
base='abfss://'+workspace_id+'@onelake.dfs.fabric.microsoft.com/'
for name in ('matches','match_teams','people','venues','deliveries','wickets','innings','toss'):
    frame=spark.read.format('delta').load(base+silver_id+'/Tables/'+name)
    if 'venue_original' in frame.columns and 'venue_id' in frame.columns:
        for original,identifier in venue_keys.items():
            frame=(frame.withColumn('venue_id',F.when(F.col('venue_original')==original,F.lit(identifier)).otherwise(F.col('venue_id')))
                   .withColumn('venue_name',F.when(F.col('venue_original')==original,F.lit(original)).otherwise(F.col('venue_name'))))
    frame.createOrReplaceTempView(name)
for table,sql in QUERIES.items():
    described(spark.sql(sql)).write.format('delta').mode('overwrite').option('overwriteSchema','true').save(base+gold_id+'/Tables/'+table)
    annotate(spark,base+gold_id+'/Tables/'+table,table)
print('Gold star projections complete; regular batting and bowling innings exclude super overs.')
record_counts(spark,base+gold_id+'/',QUERIES,'gold')
