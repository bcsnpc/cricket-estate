"""Exercise the Silver parser on every downloaded match; output stays outside git."""
import argparse,csv,json,sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'notebooks'))
from cricket_parse import TABLES,parse_document

def profile(root):
    destination=root/'profile';destination.mkdir(exist_ok=True)
    venues={r['identifier']:r for r in csv.DictReader((root/'venues.csv').open(encoding='utf8'))}
    aliases={r['name'].strip().casefold():venues[r['identifier']] for r in csv.DictReader((root/'venue_names.csv').open(encoding='utf8'))}
    aliases.update({r['name'].strip().casefold():r for r in venues.values()})
    people={r['identifier']:r['unique_name'] for r in csv.DictReader((root/'people.csv').open(encoding='utf8'))}
    streams={t:(destination/(t+'.jsonl')).open('w',encoding='utf8') for t in TABLES}
    counts=Counter();columns={};dates=[]
    try:
        for competition in ('ipl','t20i'):
            for index,path in enumerate(sorted((root/competition).glob('*.json')),1):
                source={'match_id':path.stem,'document':path.read_text(encoding='utf8'),'competition':competition,'load_batch_id':'profile'}
                tables=parse_document(source,aliases,people)
                dates.append(tables['matches'][0]['match_date'])
                for table,rows in tables.items():
                    for row in rows:
                        for name,value in row.items():
                            columns.setdefault(table,{})[name]='boolean' if isinstance(value,bool) else 'long' if isinstance(value,int) else 'double' if isinstance(value,float) else 'string'
                        streams[table].write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n')
                    counts[table]+=len(rows)
                if index%500==0:print(competition,index,flush=True)
    finally:
        for stream in streams.values():stream.close()
    result={'counts':dict(counts),'columns':columns,'date_min':min(dates),'date_max':max(dates)}
    (destination/'summary.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps({'counts':dict(counts),'date_min':min(dates),'date_max':max(dates)},indent=2))
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data-root',type=Path,required=True)
    profile(p.parse_args().data_root)
