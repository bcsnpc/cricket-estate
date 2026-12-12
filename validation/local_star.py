"""Local preflight of star SQL, not a substitute for Fabric/report validation."""
import argparse,json,sys
from pathlib import Path
import duckdb
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'notebooks'))
from cricket_gold import QUERIES

def build(root):
    db=duckdb.connect(str(root/'clean.duckdb'));db.execute("SET memory_limit='1GB'")
    for path in (root/'profile').glob('*.jsonl'):
        literal="'"+str(path).replace("'","''")+"'"
        db.execute('CREATE OR REPLACE VIEW '+path.stem+" AS SELECT * FROM read_json_auto("+literal+",format='newline_delimited',maximum_object_size=16777216)")
    for table,sql in QUERIES.items():
        db.execute('CREATE OR REPLACE TABLE '+table+' AS '+sql)
    counts={t:db.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in QUERIES}
    (root/'local-star-counts.json').write_text(json.dumps(counts,indent=2))
    print(json.dumps(counts,indent=2));db.close()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data-root',type=Path,required=True);build(p.parse_args().data_root)
