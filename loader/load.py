"""Insert complete public JSON documents. Never cleans or rewrites their fields."""
import argparse, csv, hashlib, json, random
from datetime import datetime, timedelta, timezone, date
from pathlib import Path
from sql_client import connect, execute, bulk

def normalized_hash(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()

def load(args):
    root=args.data_root.resolve(); repository=Path(__file__).resolve().parents[1]
    if root==repository or repository in root.parents:raise ValueError('Raw data must be outside git')
    files=[]
    for competition in ('ipl','t20i'):
        for path in sorted((root/competition).glob('*.json')):
            document=json.loads(path.read_bytes()); day=max(map(date.fromisoformat,document['info']['dates']))
            if document['info'].get('gender')!='male' or document['info'].get('match_type')!='T20':
                raise ValueError('Release contains a match outside the selected scope')
            files.append((day,competition,path))
    cutoff=max(day for day,_,_ in files)-timedelta(days=29)
    batches=[('historical',[x for x in files if x[0]<cutoff]),('recent',[x for x in files if x[0]>=cutoff])]
    connection=connect(args.server,args.database)
    receipt={'file_count':len(files),'recent_cutoff':cutoff.isoformat(),'batches':[]}
    try:
        execute(connection,(repository/'schema/source.sql').read_text())
        with (root/'people.csv').open(encoding='utf8',newline='') as f:
            reader=csv.DictReader(f); columns=reader.fieldnames; people=list(reader)
        assert all(name.replace('_','').isalnum() for name in columns)
        ddl=', '.join('['+name+'] nvarchar(max) NOT NULL' for name in columns)
        execute(connection,"IF OBJECT_ID('src.person_register') IS NULL CREATE TABLE src.person_register ("+ddl+")")
        existing={r['identifier'] for r in execute(connection,'SELECT identifier FROM src.person_register',rows=True)}
        bulk(connection,'src.person_register',columns,[[person[c] for c in columns] for person in people if person['identifier'] not in existing])
        execute(connection,'CREATE TABLE #documents (match_id varchar(32), competition varchar(8), file_name nvarchar(255), file_sha256 char(64), received_at varchar(40), load_batch_id varchar(64), document nvarchar(max))')
        loaded={row['file_sha256'] for row in execute(connection,'SELECT file_sha256 FROM src.match_document',rows=True)}
        for label,members in batches:
            batch='cricsheet-'+label+'-'+hashlib.sha256(''.join(hashlib.sha256(p.read_bytes()).hexdigest() for _,_,p in members).encode()).hexdigest()[:16]
            when=datetime.now(timezone.utc).replace(tzinfo=None).isoformat(timespec='microseconds')
            existing_batch=execute(connection,'SELECT CONVERT(varchar(33),received_at,126) AS received_at FROM src.load_batch WHERE load_batch_id=@p0',[batch],rows=True)
            if existing_batch:when=existing_batch[0]['received_at']
            execute(connection,'IF NOT EXISTS (SELECT 1 FROM src.load_batch WHERE load_batch_id=@p0) INSERT src.load_batch VALUES (@p0,CONVERT(datetime2,@p1),@p2)',[batch,when,len(members)])
            inserted=0
            pending=[]
            def flush():
                if not pending:return
                bulk(connection,'#documents',['match_id','competition','file_name','file_sha256','received_at','load_batch_id','document'],pending)
                execute(connection,'INSERT src.match_document SELECT match_id,competition,file_name,file_sha256,CONVERT(datetime2,received_at),load_batch_id,CAST(document AS json) FROM #documents; TRUNCATE TABLE #documents;')
                pending.clear()
            for _,competition,path in members:
                raw=path.read_bytes(); digest=hashlib.sha256(raw).hexdigest()
                if digest in loaded:continue
                pending.append([path.stem,competition,path.name,digest,when,batch,raw.decode('utf8')])
                inserted+=1; loaded.add(digest)
                if inserted%100==0:flush();print(label,inserted,flush=True)
            flush()
            receipt['batches'].append({'label':label,'batch':batch,'file_count':len(members),'inserted':inserted,'received_at':when})
        count=int(execute(connection,'SELECT COUNT_BIG(*) AS n FROM src.match_document',rows=True)[0]['n'])
        assert count==len(files); receipt['source_count']=count; receipt['roundtrips']=[]
        for _,_,path in random.Random(2026).sample(files,20):
            row=execute(connection,'SELECT CAST(document AS nvarchar(max)) AS document FROM src.match_document WHERE match_id=@p0',[path.stem],rows=True)[0]
            assert normalized_hash(json.loads(row['document']))==normalized_hash(json.loads(path.read_bytes()))
            receipt['roundtrips'].append({'match_id':path.stem,'normalized_hash_matches':True})
        receipt['json_probe']=execute(connection,"SELECT TOP(3) match_id, JSON_VALUE(document,'$.info.gender') AS gender, JSON_VALUE(document,'$.info.match_type') AS match_type FROM src.match_document ORDER BY match_id",rows=True)
        receipt['openjson_deliveries']=execute(connection,"SELECT TOP(3) m.match_id, COUNT_BIG(*) AS deliveries FROM src.match_document m CROSS APPLY OPENJSON(m.document,'$.innings') i CROSS APPLY OPENJSON(i.value,'$.overs') o CROSS APPLY OPENJSON(o.value,'$.deliveries') d GROUP BY m.match_id ORDER BY m.match_id",rows=True)
        args.receipt.write_text(json.dumps(receipt,indent=2),encoding='utf8')
        print('Source count and 20 normalized JSON round trips passed.',count,flush=True)
    finally:connection.Close()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-root',required=True,type=Path);parser.add_argument('--server',required=True)
    parser.add_argument('--database',default='cricket_src');parser.add_argument('--receipt',required=True,type=Path)
    load(parser.parse_args())
