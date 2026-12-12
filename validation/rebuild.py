"""Rebuild all local preflight artifacts and the public model/report metadata."""
import argparse,json,subprocess,sys
from pathlib import Path
import duckdb
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'notebooks'))
from cricket_gold import QUERIES
from descriptions import describe

def rebuild(root):
    commands=[['validation/profile.py','--data-root',str(root)],
              ['validation/local_star.py','--data-root',str(root)],
              ['validation/raw_metrics.py','--data-root',str(root),'--output',str(root/'raw-metrics.json')],
              ['validation/compare_local.py','--data-root',str(root)]]
    for command in commands:subprocess.run([sys.executable,*command],cwd=ROOT,check=True)
    summary=json.loads((root/'profile/summary.json').read_text())
    (ROOT/'schema/silver-columns.json').write_text(json.dumps(summary['columns'],indent=2),encoding='utf8')
    connection=duckdb.connect(str(root/'clean.duckdb'),read_only=True);schemas={}
    for table in QUERIES:
        schemas[table]={}
        for name,kind,*_ in connection.execute('DESCRIBE '+table).fetchall():
            typ='boolean' if kind=='BOOLEAN' else 'int64' if 'INT' in kind else 'double' if kind in ('FLOAT','DOUBLE') else 'string'
            schemas[table][name]=[typ,describe(name)]
    connection.close()
    (ROOT/'schema/gold-columns.json').write_text(json.dumps(schemas,indent=2),encoding='utf8')
    for command in ('powerbi/build_model.py','powerbi/build_report.py'):
        subprocess.run([sys.executable,command],cwd=ROOT,check=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data-root',type=Path,required=True);rebuild(p.parse_args().data_root)
