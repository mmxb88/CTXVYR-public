"""Strict boundary around the original R73 reservation planner."""
from planner import Budget,plan

def integer(v,low,high):
    if type(v) is not int or not low<=v<=high:raise ValueError("invalid integer")
    return v
def prepare(args):
    keys=args["keys"]
    if type(keys) is not list or not 1<=len(keys)<=16 or any(type(k) is not str or not k.strip() or len(k.encode("utf-8"))>128 for k in keys) or len(set(keys))!=len(keys):
        raise ValueError("invalid keys")
    b=args["budget"]
    if type(b) is not dict or set(b)!={"context","total_tokens","max_calls","max_group","margin"}:raise ValueError("invalid budget")
    budget=Budget(integer(b["context"],1,1048576),integer(b["total_tokens"],1,16777216),integer(b["max_calls"],1,16),integer(b["max_group"],1,16),integer(b["margin"],1,65536))
    rows=args["costs"]
    if type(rows) is not list or not 1<=len(rows)<=136:raise ValueError("invalid intervals")
    costs={}
    for row in rows:
        if type(row) is not dict or set(row)!={"start","stop","prompt_tokens","output_reserve"}:raise ValueError("invalid interval")
        a=integer(row["start"],0,len(keys)-1)
        z=integer(row["stop"],a+1,len(keys))
        if (a,z) in costs:raise ValueError("duplicate interval")
        costs[a,z]=(integer(row["prompt_tokens"],1,1048576),integer(row["output_reserve"],1,1048576))
    return keys,costs,budget

def calculate(args):
    keys,costs,budget=prepare(args)
    result=plan(keys,costs,budget)
    if result is None:return dict(feasible=False,reserved_tokens=0,calls=0,groups=[])
    groups=result["groups"]
    if not 1<=len(groups)<=budget.max_calls or result["calls"]!=len(groups):raise ValueError("invalid plan")
    offset=0
    total=0
    for g in groups:
        length=len(g["keys"]);end=offset+length
        if not 1<=length<=budget.max_group or g["keys"]!=keys[offset:end] or costs.get((offset,end))!=(g["prompt_tokens"],g["output_reserve"]) or g["margin"]!=budget.margin:raise ValueError("invalid group")
        reserved=g["prompt_tokens"]+g["output_reserve"]+g["margin"]
        if reserved>budget.context:raise ValueError("context cap")
        total+=reserved;offset=end
    if offset!=len(keys) or total!=result["reserved_tokens"] or total>budget.total_tokens:raise ValueError("total cap")
    return dict(feasible=True,**result)
