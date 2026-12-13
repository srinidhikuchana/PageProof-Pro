import os
import unittest
from unittest.mock import patch
from pathlib import Path
import rag


@patch.dict(os.environ, RAG_MODE="lite")
class Verify(unittest.TestCase):
    def setUp(self):
        self.db = rag.connect(":memory:")
        self.addCleanup(self.db.close)
        rag.index(self.db, "demo.pdf", Path("demo.pdf").read_bytes())

    def test_page(self):
        self.assertEqual(rag.search(self.db, "How does TCP ensure reliable delivery?")[0]["page"], 2)

    def test_no_match(self):
        with patch("rag.generate") as model:
            self.assertFalse(rag.ask(self.db, "photosynthesis", True)["sources"])
            model.assert_not_called()

    def test_rollback(self):
        rag.index(self.db, "empty.txt", b"original")
        with self.assertRaises(ValueError):
            rag.index(self.db, "empty.txt", b" ")
        self.assertTrue(rag.search(self.db, "original"))

    def test_replace(self):
        for word in ["apples", "pears"]:
            rag.index(self.db, "fruit.txt", word.encode())
        self.assertFalse(rag.search(self.db, "apples"))

    @patch.dict("os.environ", OPENROUTER_API_KEY="test")
    @patch("rag.generate")
    def test_citations(self, model):
        model.return_value = "Unsupported [9]"
        self.assertIn("invalid", rag.ask(self.db, "DNS", True)["answer"])
        model.return_value = "DNS translates names [1]"
        self.assertEqual(rag.ask(self.db, "DNS", True)["answer"], model.return_value)
        model.side_effect = TimeoutError
        self.assertIn("unavailable", rag.ask(self.db, "DNS", True)["answer"])
