import os
import unittest
from pathlib import Path
from unittest.mock import patch
from hybrid import fuse
from rag import ask, connect, index
from checks import conflicts


@patch.dict(os.environ, RAG_MODE="lite")
class Pro(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)

    def test_fusion(self):
        self.assertEqual(fuse(["a","b"], ["c","b"])[0], "b")

    def test_negation(self):
        docs = [dict(file="one", id=1, text="Attendance is mandatory."),
                dict(file="two", id=2, text="Attendance is not mandatory.")]
        self.assertTrue(conflicts(docs))
        docs[1]["text"] = "Attendance is mandatory."
        self.assertFalse(conflicts(docs))

    def test_numbers(self):
        for p in Path("samples").glob("*.txt"):
            index(self.db, p.name, p.read_bytes())
        self.assertEqual(len(ask(self.db, "deadline")["conflicts"]), 1)

    def test_followup(self):
        index(self.db, "demo.pdf", Path("demo.pdf").read_bytes())
        prior = [{"question": "What is DNS?"}]
        self.assertEqual(ask(self.db, "How does it work?", history=prior)["sources"][0]["page"], 1)
        self.assertFalse(ask(self.db, "photosynthesis", history=prior)["sources"])

    @unittest.skipUnless(os.getenv("RUN_MODELS"), "Set RUN_MODELS=1 for model integration")
    def test_models(self):
        os.environ["RAG_MODE"] = "hybrid"
        for p in Path("samples").glob("*.txt"):
            index(self.db, p.name, p.read_bytes())
        result = ask(self.db, "When is the project due?")
        self.assertTrue(result["conflicts"])
        self.assertIn("score", result["sources"][0])
        self.db.execute("DELETE FROM notes WHERE file='notice.txt'")
        self.assertEqual([s["file"] for s in ask(self.db, "deadline")["sources"]], ["handbook.txt"])
