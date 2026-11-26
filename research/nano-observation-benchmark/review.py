"""Join sealed blind judgments to the private archive key."""
import csv
import json
from pathlib import Path
import sys

from prepare import ROOT


def read_answers():
    answers = {}
    with (ROOT / "blind-review.tsv").open() as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            question = row["question"]
            for number, code in enumerate(row["answers"], int(row["first"])):
                handle = f"{question[0].upper()}{number:03}"
                if handle in answers or code not in ("Y", "N", "U"):
                    raise ValueError(f"Invalid blind judgment for {handle}")
                answers[handle] = {"Y": "yes", "N": "no", "U": "cannot assess"}[code]
    return answers


def join(key, answers):
    if set(answers) != {handle for entries in key.values() for handle in entries}:
        raise ValueError("Mismatch between blind review handles and the candidate key")
    for question, entries in key.items():
        for handle, candidate in entries.items():
            answer = answers[handle]
            reason = ("confirmed" if answer == candidate["answer"] else
                      "could not assess" if answer == "cannot assess" else "disagreed with the archive label")
            yield {"question": question, "handle": handle, **candidate, "blindAnswer": answer, "status": reason}


if __name__ == "__main__":
    key = json.loads(Path(sys.argv[1]).read_text())
    data = list(join(key, read_answers()))
    (ROOT / "review-results.json").write_text(json.dumps(data, indent=2) + "\n")
