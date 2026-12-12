"""Saved-connection SQL copies and sequential notebook processing."""

def definition(workspace_id, notebooks, parameters, source_connection, bronze_id):
    policy={'timeout':'0.01:00:00','retry':2,'retryIntervalInSeconds':120,'secureOutput':True,'secureInput':True}
    def task(name,notebook,dependencies,extra=None):
        values={**parameters[notebook],**(extra or {})}
        return {'name':name,'type':'TridentNotebook','dependsOn':dependencies,'policy':dict(policy),
            'typeProperties':{'notebookId':notebooks[notebook],'workspaceId':workspace_id,
                'parameters':{k:{'value':v,'type':'string'} for k,v in values.items()}}}
    def after(*names):return [{'activity':n,'dependencyConditions':['Succeeded']} for n in names]
    activities=[task('Bronze_prepare','nb_bronze_raw',[],{'phase':'prepare'})]
    for table in ('match_document','person_register','load_batch'):
        query=('SELECT match_id,competition,file_name,file_sha256,received_at,load_batch_id,'
               'CAST(document AS nvarchar(max)) AS document,SYSUTCDATETIME() AS _loaded_at,'
               'load_batch_id AS _source_batch FROM src.match_document WHERE ')
        query=({'value':"@concat('"+query+"',json(activity('Bronze_prepare').output.result.exitValue).predicate)",'type':'Expression'}
               if table=='match_document' else 'SELECT *,SYSUTCDATETIME() AS _loaded_at FROM src.['+table+']')
        sink={'type':'LakehouseTableSink','tableActionOption':'Append' if table=='match_document' else 'OverwriteSchema',
            'datasetSettings':{'type':'LakehouseTable','typeProperties':{'table':table},
                'linkedService':{'name':'cricket_bronze','properties':{'type':'Lakehouse',
                    'typeProperties':{'workspaceId':workspace_id,'artifactId':bronze_id,'rootFolder':'Tables'}}}}}
        activities.append({'name':'Copy_'+table,'type':'Copy','dependsOn':after('Bronze_prepare'),'policy':dict(policy),
            'typeProperties':{'source':{'type':'AzureSqlSource','sqlReaderQuery':query,'queryTimeout':'00:20:00','partitionOption':'None',
                'datasetSettings':{'type':'AzureSqlTable','typeProperties':{'schema':'src','table':table},
                    'externalReferences':{'connection':source_connection}}},'sink':sink,'enableStaging':False}})
    activities.extend([task('Bronze','nb_bronze_raw',after(*('Copy_'+t for t in ('match_document','person_register','load_batch'))),{'phase':'finish'}),
        task('Silver','nb_silver_parse',after('Bronze')),task('Gold','nb_gold_model',after('Silver'))])
    return {'properties':{'activities':activities,'concurrency':1}}
