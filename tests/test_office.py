"""Run with python -B -m unittest discover -s tests. No sockets or model required."""
import io
from types import SimpleNamespace
import json
import unittest
from unittest.mock import patch

import office


class MemoryRequest:
    def __init__(self, raw):
        self.raw = raw
        self.response = bytearray()

    def makefile(self, *_):
        return io.BytesIO(self.raw)

    def sendall(self, data):
        self.response.extend(data)


def call(path="/", payload=None, origin="http://127.0.0.1:8927", header=True):
    body = json.dumps(payload).encode() if payload is not None else b""
    method = "POST" if body else "GET"
    headers = [f"{method} {path} HTTP/1.0", "Host: 127.0.0.1:8927",
               f"Origin: {origin}", f"Content-Length: {len(body)}",
               "Content-Type: application/json"]
    if header:
        headers.append("X-Orbit: 1")
    s = MemoryRequest(("\r\n".join(headers) + "\r\n\r\n").encode() + body)
    office.Office(s, ("127.0.0.1", 49030), SimpleNamespace(server_port=8927))
    h, b = bytes(s.response).split(b"\r\n\r\n", 1)
    return int(h.split()[1]), b


from local_ai import SMALL, TAGS
fake_tags={"models":[{"name":SMALL, "digest":TAGS[SMALL.split(':')[1]], "size":3_000_000_000},
                     {"name":"test:cloud", "size":5_000_000},
                     {"name":"other", "remote_host":"not-local","size":1_000_001}]}
request={"model":SMALL,"system":"整理","prompt":"用中文写一段简报"}


class OfficeTests(unittest.TestCase):
    def test_assets(self):
        self.assertIn(b"orbit-local", call()[1])
        for asset in office.ASSETS:
            self.assertEqual(call("/"+asset)[0], 200)
        self.assertEqual(call("/../office.py")[0],404)

    def test_boundaries(self):
        self.assertEqual(call("/api/run",request,origin="https://example.org")[0],403)
        self.assertEqual(call("/api/models",header=False)[0],403)
        self.assertEqual(call("/api/run",{})[0],400)

    def test_reconnect_local_only(self):
        self.assertEqual(call('/api/reconnect',{},header=False)[0],403)
        self.assertEqual(call('/api/reconnect',{},origin='https://example.org')[0],403)
        self.assertEqual(call('/api/reconnect',{})[0],403)

    @patch("inference.request",return_value=fake_tags)
    def test_models(self,m):
        self.assertEqual(json.loads(call("/api/models")[1]),{"models":[SMALL]})
        self.assertEqual(call("/api/run",{**request,"model":"unlisted"})[0],503)

    @patch("inference.request",side_effect=[fake_tags,{"model_info":{"type":"decoder"}},{"response":"测试完成","metrics":{"model":SMALL}},{"models":[]}])
    def test_response(self,m):
        status,res=call("/api/run",request)
        self.assertEqual(status,200)
        self.assertEqual(json.loads(res)["text"],"测试完成")
        self.assertEqual(m.call_args_list[2].args[0],"/api/generate")
        self.assertEqual(m.call_args_list[2].args[1]["prompt"],request["prompt"])

    @patch("inference.request",side_effect=[fake_tags,{"remote_model":"fake"}])
    def test_reject_remote(self,m):
        self.assertEqual(call("/api/run",request)[0],503)
        self.assertEqual(m.call_count,2)

    @patch("office.HTTPConnection.request",side_effect=ConnectionRefusedError)
    def test_not_running(self,m):
        status,res=call("/api/models")
        self.assertEqual(status,503)
        self.assertIn("独立",json.loads(res)["error"])


if __name__ == "__main__":
    unittest.main()
