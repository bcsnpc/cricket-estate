import unittest
from pipeline.build import definition


class TransferContracts(unittest.TestCase):
    def test_saved_connection_precedes_bronze(self):
        notebooks={n:n for n in ('nb_bronze_raw','nb_silver_parse','nb_gold_model')}
        doc=definition('workspace',notebooks,{n:{} for n in notebooks},'saved-connection','bronze')
        activities=doc['properties']['activities']
        self.assertEqual(len(activities),7)
        copies=activities[1:4]
        self.assertTrue(all(a['type']=='Copy' for a in copies))
        for activity in copies:
            source=activity['typeProperties']['source']
            self.assertEqual(source['datasetSettings']['externalReferences']['connection'],'saved-connection')
            self.assertTrue(isinstance(source['sqlReaderQuery'],dict) or source['sqlReaderQuery'].startswith('SELECT '))
            self.assertNotIn('credentials',str(activity).lower())
        self.assertEqual({d['activity'] for d in activities[4]['dependsOn']},{a['name'] for a in copies})
        self.assertEqual(activities[0]['typeProperties']['parameters']['phase']['value'],'prepare')
        self.assertIn('CAST(document AS nvarchar(max))',copies[0]['typeProperties']['source']['sqlReaderQuery']['value'])
        self.assertEqual(doc['properties']['concurrency'],1)
