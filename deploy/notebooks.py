"""Generate Fabric notebook definitions from reviewed source, without credentials."""
import base64,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def definition(name, lakehouse_id, workspace_id, lakehouse_name):
    code=(ROOT/'notebooks'/f'{name}.py').read_text(encoding='utf8')
    parameters,body=code.split('# CELL',1)
    helpers=[]
    if name=='nb_silver_parse':
        helpers=[(ROOT/'notebooks/cricket_parse.py').read_text(),
                 'SILVER_COLUMNS = '+repr(json.loads((ROOT/'schema/silver-columns.json').read_text()))]
    if name=='nb_gold_model':helpers=[(ROOT/'notebooks/cricket_gold.py').read_text()]
    helpers.append((ROOT/'notebooks/descriptions.py').read_text())
    def cell(source,tags=()):
        return {'cell_type':'code','execution_count':None,'metadata':{'tags':list(tags)},'outputs':[],
                'source':source.splitlines(keepends=True)}
    notebook={'nbformat':4,'nbformat_minor':5,'cells':[cell(parameters,('parameters',)),*[cell(s) for s in helpers],cell(body)],
              'metadata':{'kernelspec':{'display_name':'Synapse PySpark','language':'python','name':'synapse_pyspark'},
                          'language_info':{'name':'python'},'dependencies':{'lakehouse':{
                              'default_lakehouse':lakehouse_id,'default_lakehouse_name':lakehouse_name,
                              'default_lakehouse_workspace_id':workspace_id,'known_lakehouses':[{'id':lakehouse_id}]}}}}
    raw=json.dumps(notebook,ensure_ascii=False).encode()
    return {'format':'ipynb','parts':[{'path':'notebook-content.ipynb','payloadType':'InlineBase64',
                                    'payload':base64.b64encode(raw).decode()}]}
