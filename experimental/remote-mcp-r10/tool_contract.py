"""Stable, explicitly read-only tool contract; descriptive text is not model instructions."""
from mcp import types

DESCRIPTIONS={
    "list_projects":"List the names of active projects belonging to the authenticated account. Returns no project content. Example arguments: {}.",
    "describe":"Return the selected project's advisory context summary and journal status. Example arguments: {\"project\":\"research\"}.",
    "lookup":"Retrieve recorded context entries by exact knowledge keys from one authorized project. Example arguments: {\"project\":\"research\",\"keys\":[\"region\"]}.",
    "audit":"Report explicit rules and possible contradictions in one authorized project. This is a diagnostic, not a truth guarantee. Example arguments: {\"project\":\"research\"}.",
    "inspect":"Report stability and logical consistency diagnostics for one authorized project. This does not authorize an action. Example arguments: {\"project\":\"research\"}."
}
PROJECT={"type":"string","minLength":1,"maxLength":32,"pattern":"^[a-z][a-z0-9-]{0,31}$","description":"Name of an active project owned by the signed-in account.","examples":["research"]}
KEYS={"type":"array","minItems":1,"maxItems":32,"description":"Exact recorded knowledge keys to retrieve.","items":{"type":"string","minLength":1,"maxLength":128},"examples":[["region"]]}
# Preserve the original engine's extension fields; validate the stable common contract.
def output_schema(name):
    properties={"action_authorized":{"type":"boolean","const":False,"description":"Always false; diagnostics do not grant permission."}}
    if name=="list_projects":
        properties["projects"]={"type":"array","items":{"type":"string","pattern":"^[a-z][a-z0-9-]{0,31}$"},"maxItems":100,"description":"Active project names."}
    else:
        properties["project"]={"type":"string","pattern":"^[a-f0-9]{32}$","description":"Immutable internal project identifier."}
        if name=="lookup":
            properties["entries"]={"type":"array","items":{"type":"object"},"description":"Recorded context entries returned by the original engine."}
    return {"type":"object","properties":properties,"required":list(properties),"additionalProperties":name!="list_projects"}

def definitions():
    return [types.Tool(name=n,description=d,inputSchema={
        "type":"object","additionalProperties":False,
        "properties":({} if n=="list_projects" else {"project":PROJECT} | ({"keys":KEYS} if n=="lookup" else {})),
        "required":[] if n=="list_projects" else ["project","keys"] if n=="lookup" else ["project"]},
        outputSchema=output_schema(n),
        annotations=types.ToolAnnotations(readOnlyHint=True,destructiveHint=False,idempotentHint=True,openWorldHint=False))
        for n,d in DESCRIPTIONS.items()]
