"""Conservative English sentence comparisons for retrieved evidence."""
import re


def conflicts(sources):
    seen = {}
    flags = []
    for source in sources:
        for sentence in re.split(r"(?<=[.!?])\s+", source["text"]):
            tokens = re.findall(r"\d+(?:\.\d+)?|[a-z]+|%", sentence.lower())
            words = [w for w in tokens if w not in {"not", "never"}]
            if sum(w.isalpha() for w in words) < 3:
                continue
            template = tuple("#" if w[0].isdigit() else w for w in words)
            values = tuple(w for w in words if w[0].isdigit())
            negated = len(tokens) != len(words)
            for old, nums, neg, text in seen.get(template, []):
                if old["file"] == source["file"]:
                    continue
                if (neg != negated and nums == values) or (neg == negated and nums != values):
                    flags.append(f'[{old["id"]}] {text}  vs  [{source["id"]}] {sentence}')
                    if len(flags) == 4:
                        return flags
            seen.setdefault(template, []).append((source, values, negated, sentence))
    return flags
