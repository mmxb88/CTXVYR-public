import json,tempfile
from aco.journal import Journal,digest
from aco.context import build_context,BudgetExceeded

def compute(spec):
    if type(spec)!=dict or set(spec)!={'project','objective','constraints','notes','budget_bytes'}:
        raise ValueError('fields')
    def check(s,n):
        if type(s)!=str or not s.strip() or len(s)>n: raise ValueError('text')
        s.encode('utf8')
        return s
    project=check(spec['project'],100)
    budget=spec['budget_bytes']
    if type(budget)!=int or not 256<=budget<=16384: raise ValueError('budget')
    rows=[('objective',check(spec['objective'],1024))]
    for field,kind in [('constraints','constraint'),('notes','hypothesis')]:
        a=spec[field]
        if type(a)!=list or len(a)>12: raise ValueError('items')
        rows.extend((kind,check(v,1024)) for v in a)
    # Single logical revision, no assertion of real-world event time.
    t='2000-01-01T00:00:00.000000Z'
    events=[dict(id=str(i),key=str(i),kind=k,value=v,version=1,source='caller',at=t,expires=None,supersedes=None,evidence=[]) for i,(k,v) in enumerate(rows)]
    with tempfile.TemporaryDirectory() as d,Journal(d,project) as j:
        j.commit(digest(events),events)
        try: data=build_context(j,as_of=t,budget_bytes=budget)
        except BudgetExceeded as e: return dict(error='critical_budget_exceeded',minimum_bytes=e.required)
        result=json.loads(data)
        return dict(context=result,context_bytes=len(data),omitted=len(events)-len(result['entries']))

