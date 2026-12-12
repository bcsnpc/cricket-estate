import copy,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'notebooks'))
from cricket_parse import parse_document

class ScorecardRules(unittest.TestCase):
    def document(self,balls):
        return {'info':{'season':'sample','dates':['2020-01-01'],'venue':'Example ground',
                        'teams':['First','Second'],'balls_per_over':6,'players':{'First':['A','B'],'Second':['C']},
                        'registry':{'people':{'A':'a','B':'b','C':'c'}}},
                'innings':[{'team':'First','overs':[{'over':0,'deliveries':balls}]}]}
    def ball(self,bat=0,extras=None,**kw):
        extras=extras or {};return {'batter':'A','non_striker':'B','bowler':'C',
                                   'runs':{'batter':bat,'extras':sum(extras.values()),'total':bat+sum(extras.values())},
                                   'extras':extras,**kw}
    def parse(self,doc):return parse_document({'document':json.dumps(doc),'match_id':'sample','competition':'sample','load_batch_id':'sample'}, {}, {})
    def test_illegal_balls_and_batting_dots(self):
        rows=self.parse(self.document([self.ball(extras={'wides':1}),self.ball(2,{'noballs':1}),self.ball(extras={'byes':2}),self.ball()]))['deliveries']
        self.assertEqual([r['is_legal_ball'] for r in rows],[False,False,True,True])
        self.assertEqual([r['balls_faced'] for r in rows],[0,1,1,1])
        self.assertEqual([r['runs_conceded'] for r in rows],[1,3,0,0])
        self.assertTrue(rows[2]['is_batting_dot']);self.assertFalse(rows[2]['is_dot_ball'])
        self.assertEqual(len({r['delivery_id'] for r in rows}),len(rows))
    def test_boundary_markers(self):
        ball=self.ball(4);ball['runs']['non_boundary']=True
        rows=self.parse(self.document([ball,self.ball(4),self.ball(6)]))['deliveries']
        self.assertEqual([r['is_four'] for r in rows],[False,True,False]);self.assertTrue(rows[2]['is_six'])
    def test_dismissal_credit_and_non_striker(self):
        kinds=['run out','retired hurt','retired not out','retired out','obstructing the field','hit the ball twice','bowled']
        balls=[self.ball(wickets=[{'kind':kind,'player_out':'B'}]) for kind in kinds]
        parsed=self.parse(self.document(balls));wickets=parsed['wickets']
        self.assertEqual([w['is_dismissal'] for w in wickets],[True,False,False,True,True,True,True])
        self.assertEqual([w['is_bowler_wicket'] for w in wickets],[False,False,False,False,False,False,True])
        self.assertTrue(all(w['player_out_id']=='b' for w in wickets))
    def test_super_over_and_source_paths(self):
        doc=self.document([self.ball()]);extra=copy.deepcopy(doc['innings'][0]);extra['super_over']=True;doc['innings'].append(extra)
        parsed=self.parse(doc)
        self.assertEqual([r['is_super_over'] for r in parsed['deliveries']],[False,True])
        self.assertTrue(all(row['json_path'].startswith('$') and row['match_id']=='sample' for rows in parsed.values() for row in rows))

if __name__=='__main__':unittest.main()
