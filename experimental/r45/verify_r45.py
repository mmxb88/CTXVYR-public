"""R45 receipt validator. This checks captured output, not the runtime sandbox."""
import json
import unittest

EXPECTED = {"results": [
    {"key": "region", "status": "available", "value": "Quebec"},
    {"key": "lease", "status": "expired", "value": None},
    {"key": "missing", "status": "missing", "value": None},
], "action_authorized": False}


def object_output(raw):
    def unique(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError("duplicate JSON key")
            out[key] = value
        return out
    obj = json.loads(raw, object_pairs_hook=unique)
    if not isinstance(obj, dict):
        raise ValueError("expected JSON object")
    return obj


def validate_list(code, stdout):
    if code != 0:
        raise ValueError("tools/list failed")
    tools = object_output(stdout).get("tools")
    if not isinstance(tools, list) or len(tools) != 1:
        raise ValueError("unexpected tool inventory")
    if not isinstance(tools[0], dict) or tools[0].get("name") != "ctxvyr_lookup":
        raise ValueError("unexpected tool name")


def validate_lookup(code, stdout):
    if code != 0:
        raise ValueError("lookup failed")
    obj = object_output(stdout)
    if obj.get("isError", False) is not False:
        raise ValueError("lookup error")
    content = obj.get("content")
    if not isinstance(content, list) or len(content) != 1:
        raise ValueError("unexpected content")
    item = content[0]
    if not isinstance(item, dict) or item.get("type") != "text":
        raise ValueError("unexpected content type")
    payload = object_output(item["text"])
    if payload != EXPECTED or payload.get("action_authorized") is not False:
        raise ValueError("unexpected lookup payload")


def validate_refusal(code, stdout, stderr):
    # Only explicit refusal qualifies; generic errors and timeouts do not.
    if code == 1 and not stdout.strip() and stderr.strip() in (
        "Failed to call tool ctxvyr_lookup: MCP error -32602: Lookup refused",
        "Failed to call tool ctxvyr_lookup: MCP error -32000: Lookup refused",
        "Failed to call tool ctxvyr_lookup: Lookup refused",
    ):
        return
    if code == 0:
        obj = object_output(stdout)
        if obj.get("isError") is True and obj.get("content") == [
            {"type": "text", "text": "Lookup refused"}
        ]:
            return
    raise ValueError("no recognized explicit refusal")


class SyntheticTests(unittest.TestCase):
    def test_list(self):
        validate_list(0, '{"tools":[{"name":"ctxvyr_lookup"}]}')

    def test_wrong_inventory(self):
        with self.assertRaises(ValueError):
            validate_list(0, '{"tools":[]}')

    def test_lookup(self):
        validate_lookup(0, json.dumps({"content": [
            {"type": "text", "text": json.dumps(EXPECTED)}]}))

    def test_numeric_false(self):
        bad = dict(EXPECTED, action_authorized=0)
        with self.assertRaises(ValueError):
            validate_lookup(0, json.dumps({"content": [
                {"type": "text", "text": json.dumps(bad)}]}))

    def test_duplicate_keys(self):
        with self.assertRaises(ValueError):
            object_output('{"x":1,"x":2}')

    def test_protocol_refusal(self):
        validate_refusal(1, "", "Failed to call tool ctxvyr_lookup: MCP error -32602: Lookup refused")

    def test_tool_refusal(self):
        validate_refusal(0, '{"isError":true,"content":[{"type":"text","text":"Lookup refused"}]}', "")

    def test_timeout(self):
        with self.assertRaises(ValueError):
            validate_refusal(124, "", "Lookup refused")

    def test_generic_failure(self):
        with self.assertRaises(ValueError):
            validate_refusal(1, "", "Failed to connect to MCP server: Lookup refused")

    def test_success_is_not_refusal(self):
        with self.assertRaises(ValueError):
            validate_refusal(0, '{"content":[{"type":"text","text":"Lookup refused"}]}', "")


if __name__ == "__main__":
    unittest.main()
