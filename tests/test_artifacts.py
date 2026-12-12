import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'powerbi'))
from build_model import build

class ArtifactContracts(unittest.TestCase):
    def test_report_fields_exist_in_the_model(self):
        model=build()['model'];tables={t['name']:t for t in model['tables']}
        for path in (ROOT/'powerbi/CricketAnalytics.Report/definition/pages').rglob('visual.json'):
            visual=json.loads(path.read_text(encoding='utf8'))['visual']
            for state in visual.get('query',{}).get('queryState',{}).values():
                for projection in state['projections']:
                    definition=projection['field'];kind=next(iter(definition));value=definition[kind]
                    table=tables[value['Expression']['SourceRef']['Entity']]
                    members=table['measures'] if kind=='Measure' else table['columns']
                    self.assertIn(value['Property'],{m['name'] for m in members},str(path))
    def test_metadata_and_relationship_keys(self):
        model=build()['model'];tables={t['name']:t for t in model['tables']}
        for table in tables.values():
            self.assertTrue(table['description'])
            self.assertTrue(all(c['description'] for c in table['columns']))
            for measure in table.get('measures',[]):
                self.assertTrue(measure['description']);self.assertIn(measure['displayFolder'],('Batting','Bowling','Matches','Phases','Venues'))
        for relation in model['relationships']:
            for side in ('from','to'):
                self.assertIn(relation[side+'Column'],{c['name'] for c in tables[relation[side+'Table']]['columns']})
    def test_slicer_groups_keep_identical_fields(self):
        groups={};page_count=0
        for page in (ROOT/'powerbi/CricketAnalytics.Report/definition/pages').glob('*/page.json'):page_count+=1
        self.assertEqual(page_count,7)
        for path in (ROOT/'powerbi/CricketAnalytics.Report/definition/pages').rglob('visual.json'):
            visual=json.loads(path.read_text(encoding='utf8'))['visual']
            if 'syncGroup' not in visual:continue
            name=visual['syncGroup']['groupName'];field=visual['query']['queryState']['Values']['projections'][0]['field']
            if name in groups:self.assertEqual(groups[name],field)
            groups[name]=field
        self.assertGreaterEqual(len(groups),4)

if __name__=='__main__':unittest.main()


def test_tabular_names_do_not_collide():
    from build_model import build
    for table in build()["model"]["tables"]:
        names=[v["name"].casefold() for v in table["columns"]+table.get("measures",[])]
        assert len(names)==len(set(names)),table["name"]
