"""Compare independent raw metrics with the clean local star preflight."""
import argparse,json,math
from pathlib import Path
import duckdb

QUERIES={
'Matches':('fact_match','COUNT(*)'),
'Runs':('fact_batting_innings','SUM(runs)'),
'Balls Faced':('fact_batting_innings','SUM(balls_faced)'),
'Strike Rate':('fact_batting_innings','100.0*SUM(runs)/NULLIF(SUM(balls_faced),0)'),
'Sixes':('fact_batting_innings','SUM(sixes)'),
'Legal Balls':('fact_bowling_innings','SUM(legal_balls)'),
'Runs Conceded':('fact_bowling_innings','SUM(runs_conceded)'),
'Economy':('fact_bowling_innings','6.0*SUM(runs_conceded)/NULLIF(SUM(legal_balls),0)'),
'Total Runs':('fact_match','SUM(total_runs)'),
'Run Rate':('fact_match','6.0*SUM(total_runs)/NULLIF((SELECT SUM(legal_balls) FROM fact_bowling_innings b WHERE b.match_id=fact_match.match_id),0)'),
'Avg First-Innings Score':('fact_match','AVG(first_innings_score) FILTER (WHERE is_completed)')}

def compare(root):
    db=duckdb.connect(str(root/'clean.duckdb'),read_only=True);checked=[]
    for metric in json.loads((root/'raw-metrics.json').read_text()):
        table,expression=QUERIES[metric['measure']];scope={'competition':metric['competition'],'season':metric['season'],**metric['scope']}
        sql='SELECT '+expression+' FROM '+table+' WHERE '+' AND '.join(k+'=?' for k in scope)
        if metric['measure']=='Run Rate':
            sql='SELECT 6.0*SUM(total_runs)/(SELECT SUM(legal_balls) FROM fact_bowling_innings WHERE match_id=?) FROM fact_match WHERE match_id=?'
            actual=db.execute(sql,[scope['match_id'],scope['match_id']]).fetchone()[0]
        else:actual=db.execute(sql,list(scope.values())).fetchone()[0]
        assert math.isclose(float(actual),metric['value'],rel_tol=1e-10,abs_tol=1e-8),(metric['measure'],scope,actual,metric['value'])
        checked.append({**metric,'local_star_value':actual,'matches':True})
    (root/'local-metric-comparison.json').write_text(json.dumps(checked,indent=2));print('All independent local preflight comparisons passed:',len(checked))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data-root',type=Path,required=True);compare(p.parse_args().data_root)
