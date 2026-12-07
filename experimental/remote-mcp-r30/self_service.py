"""Owner-only account enrollment and empty-project creation inside anchored vault."""
from catalog import slug,Refused,Conflict
from ingest import unique,fail_constant
import json

class Unchanged(Exception):
    def __init__(self,result):self.result=result

def list_owned(vault,identity):
    with vault.session() as cat:
        with cat.transaction() as db:
            row=db.execute("SELECT enabled FROM accounts WHERE id=?",(identity.account,)).fetchone()
        if row is None:return {"registered":False,"projects":[]}
        if row["enabled"]!=1:raise Refused("account unavailable")
        return {"registered":True,"projects":cat.list(identity.account)}

def create_owned(vault,identity,project):
    slug(project)
    try:
        with vault.session(write=True) as cat:
            # Original catalog refuses disabled identities and enforces account quota.
            cat.register(identity.account)
            existing=cat.list(identity.account)
            for item in existing:
                if item["slug"]==project:
                    raise Unchanged({"project":item,"created":False,"action_authorized":False})
            item=cat.create(identity.account,project)
            result={"project":item,"created":True,"action_authorized":False}
        return result
    except Unchanged as e:
        return e.result

def decode_create(raw):
    if not 1<=len(raw)<=512:raise ValueError("invalid request size")
    d=json.loads(raw,object_pairs_hook=unique,parse_constant=fail_constant)
    if type(d) is not dict or set(d)!={"project","confirm"}:raise ValueError("invalid project request")
    project=slug(d["project"])
    if d["confirm"]!="CREATE "+project:raise ValueError("explicit confirmation required")
    return project
