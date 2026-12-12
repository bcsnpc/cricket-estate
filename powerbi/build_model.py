"""Generate PBIP/TMDL and a deployment definition from described Gold fields."""
import argparse,json,sys
from pathlib import Path
from uuid import uuid5,NAMESPACE_URL
sys.path.insert(0,str(Path(__file__).resolve().parent))
from measures import measures
ROOT=Path(__file__).resolve().parents[1]
def tag(name):return str(uuid5(NAMESPACE_URL,'cricsheet-star/'+name))
def quoted(name):return "'"+name.replace("'","''")+"'"

def build(endpoint='',database=''):
    schemas=json.loads((ROOT/'schema/gold-columns.json').read_text())
    tables=[];relationships=[]
    dimensions={'competition':('dim_competition','competition'),'season':('dim_season','season'),
                'venue_id':('dim_venue','venue_id'),'match_date':('dim_date','match_date')}
    for name,columns in schemas.items():
        fields=[{'name':c,'dataType':typ,'sourceColumn':c,'summarizeBy':'none','description':description,
                 'lineageTag':tag(name+'/'+c),'isHidden':name.startswith('fact_')}
                for c,(typ,description) in columns.items()]
        table={'name':name,'description':'Cricsheet '+name.replace('_',' ')+'. See the described fields for grain and scorecard rules.',
               'lineageTag':tag(name),'columns':fields,'partitions':[{'name':name,'mode':'directLake',
               'source':{'type':'entity','schemaName':'dbo','entityName':name,'expressionSource':'GoldSource'}}]}
        if name=='dim_phase':table['measures']=[{**m,'lineageTag':tag('measure/'+m['name'])} for m in measures()]
        tables.append(table)
        if not name.startswith('fact_'):continue
        links=[(c,*target,True) for c,target in dimensions.items() if c in columns]
        if 'phase' in columns:links.append(('phase','dim_phase','phase',True))
        if name=='fact_delivery':
            links.extend([('batter_id','dim_player','player_id',True),('bowler_id','dim_player','player_id',False),
                          ('batting_team','dim_team','team_name',True),('bowling_team','dim_team','team_name',False)])
        elif 'player_id' in columns:links.extend([('player_id','dim_player','player_id',True),('team_name','dim_team','team_name',True)])
        for column,target,key,active in links:
            relationships.append({'name':tag(name+'/'+column+'/'+target),'fromTable':name,'fromColumn':column,
                                  'toTable':target,'toColumn':key,'fromCardinality':'many','toCardinality':'one',
                                  'crossFilteringBehavior':'oneDirection','isActive':active})
    model={'compatibilityLevel':1604,'model':{'culture':'en-US','sourceQueryCulture':'en-US',
           'defaultPowerBIDataSourceVersion':'powerBI_V3','discourageImplicitMeasures':True,
           'expressions':[{'name':'SqlEndpoint','kind':'m','expression':json.dumps(endpoint)+' meta [IsParameterQuery=true,Type="Text",IsParameterQueryRequired=true]'},
                          {'name':'SqlDatabase','kind':'m','expression':json.dumps(database)+' meta [IsParameterQuery=true,Type="Text",IsParameterQueryRequired=true]'},
                          {'name':'GoldSource','kind':'m','expression':('let Source = Sql.Database('+json.dumps(endpoint)+', '+json.dumps(database)+') in Source') if endpoint and database else 'Sql.Database(SqlEndpoint, SqlDatabase)'}],
           'tables':tables,'relationships':relationships}}
    return model

def save_public():
    folder=ROOT/'powerbi/CricketAnalytics.SemanticModel';folder.mkdir(parents=True,exist_ok=True)
    model=build()
    (folder/'definition.pbism').write_text(json.dumps({'version':'1.0','settings':{}},indent=2))
    definition=folder/'definition';definition.mkdir(exist_ok=True)
    (definition/'database.tmdl').write_text('database\n\tcompatibilityLevel: 1604\n')
    (definition/'model.tmdl').write_text('model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n\tdiscourageImplicitMeasures\n'+''.join('\nref table '+quoted(t['name'])+'\n' for t in model['model']['tables']))
    expressions=[]
    for e in model['model']['expressions']:expressions.append('expression '+e['name']+' = '+e['expression']+'\n\tkind: m\n')
    (definition/'expressions.tmdl').write_text('\n'.join(expressions))
    td=definition/'tables';td.mkdir(exist_ok=True)
    for table in model['model']['tables']:
        lines=['/// '+table['description'],'table '+quoted(table['name']),'\tlineageTag: '+table['lineageTag']]
        for c in table['columns']:
            lines+=['','\t/// '+c['description'],'\tcolumn '+quoted(c['name']),'\t\tdataType: '+c['dataType'],
                    '\t\tsummarizeBy: none','\t\tsourceColumn: '+c['sourceColumn'],'\t\tlineageTag: '+c['lineageTag']]
            if c['isHidden']:lines.append('\t\tisHidden')
        for m in table.get('measures',[]):
            lines+=['','\t/// '+m['description'],'\tmeasure '+quoted(m['name'])+' = '+m['expression'],
                    '\t\tdisplayFolder: '+m['displayFolder'],'\t\tlineageTag: '+m['lineageTag']]
            if m['formatString']:lines.append('\t\tformatString: '+m['formatString'])
        lines+=['','\tpartition '+quoted(table['name'])+' = entity','\t\tmode: directLake','\t\tsource',
                '\t\t\tentityName: '+table['name'],'\t\t\tschemaName: dbo','\t\t\texpressionSource: GoldSource']
        (td/(table['name']+'.tmdl')).write_text('\n'.join(lines)+'\n',encoding='utf8')
    rel=[]
    for r in model['model']['relationships']:
        rel+=['relationship '+r['name'],'\tfromColumn: '+r['fromTable']+'.'+r['fromColumn'],
              '\ttoColumn: '+r['toTable']+'.'+r['toColumn'],'\tcrossFilteringBehavior: oneDirection']
        if not r['isActive']:rel.append('\tisActive: false')
        rel.append('')
    (definition/'relationships.tmdl').write_text('\n'.join(rel))
    (ROOT/'powerbi/CricketAnalytics.pbip').write_text(json.dumps({'version':'1.0','artifacts':[{'report':{'path':'CricketAnalytics.Report'}}],'settings':{'enableAutoRecovery':True}},indent=2))
    print('Generated Direct Lake model and TMDL; deployment parameters contain no credentials.')
if __name__=='__main__':save_public()
