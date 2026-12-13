"""Run with the isolated RAGAS environment."""
import asyncio
import json
from pathlib import Path
from statistics import mean
from ragas import SingleTurnSample
from ragas.metrics import IDBasedContextPrecision, IDBasedContextRecall


async def main():
    rows = json.loads(Path("retrieval.json").read_text())
    precision, recall = IDBasedContextPrecision(), IDBasedContextRecall()
    for row in rows:
        sample = SingleTurnSample(retrieved_context_ids=list(map(str, row["found"])),
                                  reference_context_ids=list(map(str, row["expected"])))
        row["precision@2"] = await precision.single_turn_ascore(sample) if row["found"] else 0
        row["recall@2"] = await recall.single_turn_ascore(sample) if row["found"] else 0
    for mode in ["lite", "hybrid"]:
        for metric in ["precision@2", "recall@2"]:
            print(mode, metric, round(mean(r[metric] for r in rows if r["mode"] == mode), 3))
    Path("scores.json").write_text(json.dumps(rows, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
