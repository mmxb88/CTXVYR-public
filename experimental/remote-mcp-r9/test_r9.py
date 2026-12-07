import json
import os
from pathlib import Path
import tempfile
import unittest
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from jsonschema import Draft202012Validator
from test_engine import Tests as EngineFixture
from journal_catalog import JournalCatalog
from bridge import invoke, structured
from backup import seal, restore
from catalog import Refused

class R9(EngineFixture):
    async def test_structured(self):
        tools=(await self.rpc("tools/list")).json()["result"]["tools"]
        self.assertEqual(len(tools),5)
        for tool in tools:
            schema=tool["outputSchema"]
            Draft202012Validator.check_schema(schema)
            name=tool["name"]
            args={} if name=="list_projects" else {"project":"work"}
            if name=="lookup": args["keys"]=["region"]
            result=await self.call(name,args)
            self.assertFalse(result["isError"],result)
            value=result["structuredContent"]
            self.assertEqual(value,json.loads(result["content"][0]["text"]))
            Draft202012Validator(schema).validate(value)
        with self.assertRaises(ValueError): structured("list_projects",{"projects":[],"action_authorized":True})
        bad=await self.call("lookup",{"project":"research","keys":["region"]},user="b")
        self.assertTrue(bad["isError"])
        self.assertNotIn("structuredContent",bad)
    async def test_encrypted_restore(self):
        key=AESGCM.generate_key(bit_length=256)
        dest=Path(self.tmp.name)/"restored"
        self.cat.disable(self.b)
        blob=seal(self.root,key)
        self.assertNotIn(b"SQLite format 3",blob)
        self.assertNotIn(b"Quebec",blob)
        self.assertNotEqual(blob,seal(self.root,key))
        restore(blob,key,dest)
        recovered=JournalCatalog(dest)
        result=invoke("lookup",{"project":"work","keys":["region"]},recovered,self.a)
        self.assertFalse(result.isError)
        self.assertEqual(result.structuredContent["entries"][0]["value"],"Quebec")
        with self.assertRaises(Refused): recovered.list(self.b)
        with self.assertRaises(ValueError): restore(blob,key,dest)
    async def test_tamper_and_wrong_key(self):
        key=AESGCM.generate_key(bit_length=256)
        blob=seal(self.root,key)
        dest=Path(self.tmp.name)/"failed"
        with self.assertRaises(InvalidTag): restore(blob[:-1]+bytes([blob[-1]^1]),key,dest)
        with self.assertRaises(InvalidTag): restore(blob,AESGCM.generate_key(bit_length=256),dest)
        self.assertFalse(dest.exists())
        (self.root/"unexpected").write_text("x")
        with self.assertRaises(ValueError): seal(self.root,key)

if __name__=="__main__":
    suite=unittest.TestSuite(R9(name) for name in ("test_structured","test_encrypted_restore","test_tamper_and_wrong_key"))
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful(): raise SystemExit(1)
