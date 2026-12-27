from workers import DurableObject,WorkerEntrypoint,Response
from core import compute
import json

class ContextCompute(DurableObject):
    async def fetch(self,request):
        if request.method!='POST' or request.url!='https://context.internal/compute':
            return Response('',status=404)
        try:
            raw=await request.text()
            if len(raw.encode())>24576: raise ValueError()
            result=compute(json.loads(raw))
            return Response(json.dumps(result),headers={'Content-Type':'application/json','Cache-Control':'no-store'})
        except ValueError: return Response('',status=400)
        except Exception: return Response('',status=503)

class Default(WorkerEntrypoint):
    async def fetch(self,request):return Response('',status=404)

