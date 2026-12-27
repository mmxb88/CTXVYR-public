import unittest
from core import compute

CASE = {
    "project": "CTXVYR",
    "objective": "Utiliser le moteur de contexte depuis les trois applications.",
    "constraints": [
        "Cloudflare sans dépendance au PC",
        "Budget supplémentaire de 0 CAD"
    ],
    "notes": [
        "Claude utilise POST /mcp",
        "ChatGPT utilise POST /mcp/"
    ],
    "budget_bytes": 1300
}

class NativeContextTests(unittest.TestCase):
    def test_cloud_parity(self):
        r = compute(CASE)
        self.assertEqual((r['context_bytes'], r['omitted']), (1229, 0))
        self.assertEqual(r['context']['checkpoint'], '4fb417f2b6fca3da799cd63ecf06cdc6434fe3bb460677313052a8559b58b543')

    def test_budget(self):
        self.assertEqual(compute(dict(CASE,budget_bytes=850)), {'error':'critical_budget_exceeded','minimum_bytes':851})
        r = compute(dict(CASE,budget_bytes=851))
        self.assertEqual(r['omitted'],2)
        self.assertEqual([e['kind'] for e in r['context']['entries']], ['objective','constraint','constraint'])

    def test_isolation(self):
        r = compute(dict(CASE,project='Other',constraints=[],notes=[],objective='Test'))
        self.assertEqual(len(r['context']['entries']),1)
        self.assertNotIn('Cloudflare',str(r))

    def test_validation(self):
        for change in [dict(notes=[''] ),dict(constraints=['x']*13),dict(budget_bytes=True),dict(extra='x')]:
            with self.assertRaises(ValueError):
                compute(dict(CASE,**change))

