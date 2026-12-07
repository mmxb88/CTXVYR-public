"""R17 exact structured answer comparison, adapted from the a7 abstention research.
Advisory only: no truth inference, output repair, action permission, or enforcement on AI clients.
"""
import json
import math

STATUSES={"available","missing","expired","unsupported"}
def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError("duplicate JSON member")
        result[k]=v
    return result
def bad(_):raise ValueError("nonfinite JSON")
def canonical(v):
    return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False)
def bounded(v,depth=0):
    if depth>16:raise ValueError("candidate depth")
    if type(v) is dict:
        for x in v.values():bounded(x,depth+1)
    elif type(v) is list:
        for x in v:bounded(x,depth+1)
    elif type(v) is float and not math.isfinite(v):raise ValueError("nonfinite value")
def compare(report,project,keys,candidate):
    if report.get("schema")!="aco-retrieval-v1" or report.get("project")!=project or report.get("action_authorized") is not False:
        raise ValueError("lookup contract mismatch")
    statuses={}
    for row in report["statuses"]:
        key,status=row["key"],row["status"]
        if key not in keys or key in statuses or status not in STATUSES:raise ValueError("lookup status mismatch")
        statuses[key]=status
    if set(statuses)!=set(keys):raise ValueError("lookup coverage mismatch")
    expected={}
    for key,status in statuses.items():
        matches=[e for e in report["entries"] if e["key"]==key]
        if len(matches)!=(1 if status=="available" else 0):raise ValueError("ambiguous lookup")
        expected[key]={"key":key,"status":status,"value":matches[0]["value"] if matches else None}
    try:
        d=json.loads(candidate,object_pairs_hook=unique,parse_constant=bad)
        bounded(d)
        if type(d) is not dict or set(d)!={"results","action_authorized"} or d["action_authorized"] is not False or type(d["results"]) is not list:return False
        if len(d["results"])!=len(keys):return False
        seen=set()
        for row in d["results"]:
            if type(row) is not dict or set(row)!={"key","status","value"} or type(row["key"]) is not str:return False
            k=row["key"]
            if k in seen or k not in expected or canonical(row)!=canonical(expected[k]):return False
            seen.add(k)
        return seen==set(keys)
    except (ValueError,TypeError,RecursionError,OverflowError):
        return False
