"""Focused offline checks for the unified crop/livestock reference lookup."""
import ast
from pathlib import Path
import re
import unittest

import pandas as pd

source = (Path(__file__).resolve().parents[1] / 'main.py').read_text(encoding='utf-8')
tree = ast.parse(source)
nodes = [node for node in tree.body if (
    isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id.startswith('_HEALTH_') for t in node.targets)
) or (isinstance(node, ast.FunctionDef) and node.name in {'_health_tokens', 'search_health_references'})]
namespace = {'re': re}
exec(compile(ast.Module(body=nodes, type_ignores=[]), 'main.py', 'exec'), namespace)
search = namespace['search_health_references']

class HealthSearchTests(unittest.TestCase):
    def setUp(self):
        self.crops = pd.DataFrame([
            {'Crop': 'Maize', 'Issue': 'Example streak', 'Symptom': 'Yellow streaks along leaves'},
            {'Crop': 'Maize', 'Issue': 'Example pest', 'Symptom': 'Holes in leaves'},
            {'Crop': 'Beans', 'Issue': 'Bean issue', 'Symptom': 'Yellow leaves'},
            {'Crop': 'Milk', 'Issue': 'Udder issue', 'Symptom': 'Swollen udder'},
        ])
        self.animals = pd.DataFrame([
            {'Animal': 'Chicken', 'Issue': 'Example poultry illness', 'Symptom': 'Twisted neck and diarrhoea'},
            {'Animal': 'Cattle', 'Issue': 'Example cattle illness', 'Symptom': 'Blisters on feet'},
        ])

    def test_crop_match_is_subject_specific(self):
        result = search(self.crops, 'Crop', 'Maize', 'yellowish leaves')
        self.assertEqual(result['status'], 'ok')
        self.assertTrue(all(row.Crop == 'Maize' for row, _, _ in result['matches']))
        self.assertIn('yellow', result['matches'][0][1])

    def test_livestock_match(self):
        result = search(self.animals, 'Animal', 'Chicken', 'twisted neck')
        self.assertEqual(result['status'], 'ok')
        self.assertEqual(result['matches'][0][0].Animal, 'Chicken')

    def test_no_match_does_not_return_all_animals(self):
        self.assertEqual(search(self.animals, 'Animal', 'Chicken', 'cough')['status'], 'no_match')

    def test_subject_only_is_not_a_symptom(self):
        self.assertEqual(search(self.animals, 'Animal', 'Chicken', 'chicken')['status'], 'need_symptom')
        self.assertEqual(search(self.crops, 'Crop', 'Maize', 'maize')['status'], 'need_symptom')

    def test_no_empty_query(self):
        self.assertEqual(search(self.crops, 'Crop', 'Maize', '')['status'], 'need_symptom')

    def test_refuses_negation(self):
        for query in ('no yellow leaves', 'not yellow', 'without yellow', "isn't yellow"):
            with self.subTest(query=query):
                self.assertEqual(search(self.crops, 'Crop', 'Maize', query)['status'], 'negated')

    def test_partial_match_reports_unmatched(self):
        result = search(self.crops, 'Crop', 'Maize', 'yellow blisters')
        self.assertIn('blisters', result['matches'][0][2])

    def test_missing_data(self):
        self.assertEqual(search(None, 'Crop', 'Maize', 'yellow')['status'], 'data_error')
        self.assertEqual(search(pd.DataFrame({'Crop': ['Maize']}), 'Crop', 'Maize', 'yellow')['status'], 'data_error')

    def test_invalid_subject(self):
        self.assertEqual(search(self.crops, 'Crop', '', 'yellow')['status'], 'choose_subject')
        self.assertEqual(search(self.crops, 'Crop', 'Unknown', 'yellow')['status'], 'choose_subject')

    def test_milk_reference(self):
        self.assertEqual(search(self.crops, 'Crop', 'Milk', 'swollen udder')['status'], 'ok')

    def test_top_three_limit(self):
        frame = pd.DataFrame([{'Crop':'Maize','Issue':str(i),'Symptom':'yellow leaf'} for i in range(8)])
        self.assertEqual(len(search(frame, 'Crop', 'Maize', 'yellow')['matches']), 3)

if __name__ == '__main__':
    unittest.main()
