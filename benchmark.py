"""Collect only page identifiers from the demo corpus, without calling OpenRouter."""
import json
import os
from pathlib import Path
from dotenv import load_dotenv
from rag import ask, connect, index

load_dotenv()
cases = [
    ("What is DNS?", [1]),
    ("How does TCP ensure reliable delivery?", [2]),
    ("What guarantees does UDP provide?", [3]),
    ("How are website names converted to numerical addresses?", [1]),
    ("Which protocol resends missing packets?", [2]),
    ("Compare TCP and UDP", [2, 3]),
]
db = connect(":memory:")
index(db, "demo.pdf", Path("demo.pdf").read_bytes())
results = []
for mode in ["lite", "hybrid"]:
    os.environ["RAG_MODE"] = mode
    for question, expected in cases:
        sources = ask(db, question)["sources"]
        results.append(dict(mode=mode, question=question, expected=expected,
                            found=[s["page"] for s in sources][:2]))
Path("retrieval.json").write_text(json.dumps(results, indent=2))
