# Created and owned by Shoukhin.
import unittest,json
from tool import redact,pairs,reject,MARKER
def run(doc,*p):return redact({"document":doc,"pointers":list(p)})
class Tests(unittest.TestCase):
    def test_nested(self):
        doc={"a":{"b":"demo","c":2}};r=run(doc,"/a/b")
        self.assertEqual(r["document"]["a"],{"b":MARKER,"c":2});self.assertEqual(doc["a"]["b"],"demo")
    def test_array(self):self.assertEqual(run([1,2],"/1")["document"],[1,MARKER])
    def test_escape(self):self.assertEqual(run({"a/b":{"~x":1}},"/a~1b/~0x")["document"],{"a/b":{"~x":MARKER}})
    def test_empty_key(self):self.assertEqual(run({"":1},"/")["document"],{"":MARKER})
    def test_root(self):self.assertEqual(run({"a":1},"")["document"],MARKER)
    def test_overlap(self):
        for rules in (["/a","/a"],["/a","/a/b"],["","/a"]):
            with self.assertRaises(ValueError):run({"a":{"b":1}},*rules)
    def test_missing_or_index(self):
        for doc,p in (({"a":1},"/b"),([1],"/01"),([1],"/-"),([1],"/2"),({"a":1},"/a/b"),({"a":1},"a"),({"~":1},"/~2")):
            with self.assertRaises(ValueError):run(doc,p)
    def test_json_validation(self):
        with self.assertRaises(ValueError):json.loads('{"a":1,"a":2}',object_pairs_hook=pairs)
        with self.assertRaises(ValueError):json.loads("NaN",parse_constant=reject)
        with self.assertRaises(ValueError):run({"a":float("inf")},"/a")
    def test_multiple(self):self.assertEqual(run({"a":1,"b":2},"/b","/a")["applied"],2)
