"""Cross-module regressions. Set PYTHONPATH to the deployed native module snapshot."""
import unittest
from inspection import inspect_snapshot
from core import compute

class EngineInvariants(unittest.TestCase):
    def review(self,tasks):
        return inspect_snapshot('review_project_tasks',dict(project='Fixture',objective='Review',tasks=tasks))
    def task(self,id,status='pending',deps=None,**extra):
        return dict(id=id,status=status,depends_on=deps or [],**extra)
    def test_transitive_blockers(self):
        r=self.review([self.task('a'),self.task('b',deps=['a']),self.task('c',deps=['b'])])
        self.assertEqual([t['effective'] for t in r['progress']['tasks']],['pending','blocked','blocked'])
    def test_cycles_refused(self):
        for tasks in [[self.task('a',deps=['a'])],[self.task('a',deps=['b']),self.task('b',deps=['a'])]]:
            self.assertEqual(self.review(tasks)['error'],'cyclic_dependencies')
    def test_completion_requires_evidence(self):
        self.assertEqual(self.review([self.task('a','complete')])['error'],'completion_evidence_required')
    def test_supplied_evidence_never_verifies_truth(self):
        r=self.review([self.task('a','complete',evidence='Fictional caller claim')])
        self.assertFalse(r['evidence_verified']);self.assertFalse(r['action_authorized'])
    def test_missing_dependency_blocks(self):
        r=self.review([self.task('a',deps=['missing'])])
        self.assertEqual(r['progress']['tasks'][0]['effective'],'blocked')
    def test_conflicting_claims_stay_unresolved(self):
        claims=[dict(scope='s',subject='x',predicate='state',value=v,source='caller',evidence='unverified') for v in ['yes','no']]
        r=inspect_snapshot('compare_project_claims',dict(project='Fixture',claims=claims))
        self.assertEqual(r['claims']['disagreements'][0]['resolution'],'unresolved');self.assertFalse(r['evidence_verified'])
    def test_repeated_attempts_trigger_review(self):
        r=inspect_snapshot('detect_action_loops',dict(project='Fixture',objective='Review',tasks=[self.task('a')],attempts=[dict(task='a',action='repeat')]*4))
        self.assertEqual(r['loops']['items'][0]['status'],'review_required')
    def test_budget_never_drops_required_context(self):
        for budget in [256,512,1024,2048,4096,16384]:
            r=compute(dict(project='Fixture',objective='Required objective',constraints=['Mandatory rule'],notes=['Optional '+str(i) for i in range(12)],budget_bytes=budget))
            if 'error' in r:self.assertEqual(r['error'],'critical_budget_exceeded');continue
            self.assertLessEqual(r['context_bytes'],budget)
            values=[x['value'] for x in r['context']['entries']]
            self.assertIn('Required objective',values);self.assertIn('Mandatory rule',values)
    def test_determinism_and_project_isolation(self):
        a=dict(project='A',objective='Secret A',constraints=[],notes=[],budget_bytes=16384)
        first=compute(a);compute({**a,'project':'B','objective':'Secret B'})
        self.assertEqual(first,compute(a));self.assertNotIn('Secret B',str(first))

if __name__=='__main__':unittest.main()
