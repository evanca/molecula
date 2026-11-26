"""Run isolated blinded image assessments for the frozen confirmation set."""

import argparse
from pathlib import Path

import phone_study
from prepare_confirmation_reviews import PREDICTIONS, REVIEW_PLAN, REVIEW_PROMPT
from study import read, save, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    args = parser.parse_args()
    plan = read(REVIEW_PLAN)
    if plan["predictionSha256"] != sha(PREDICTIONS) or plan["promptSha256"] != sha(REVIEW_PROMPT):
        raise ValueError("Frozen predictions or prompt changed")
    # The runner derives handle ranges from sheet position.
    for sealed in plan["passes"].values():
        sheets = sealed["sheets"]
        sealed["sheets"] = dict(sorted(
            sheets.items(), key=lambda item: int(Path(item[0]).stem.rsplit("-", 1)[1])
        ))

    # Expose the sealed files under the names the existing runner expects.
    save(args.cache / "protocol.json", plan)
    for wave in plan["passes"]:
        folder = args.cache / f"pass-{wave}"
        sealed_prompt = folder / REVIEW_PROMPT.name
        if sha(sealed_prompt) != plan["promptSha256"]:
            raise ValueError(f"Prompt changed for wave {wave}")
        (folder / phone_study.PROMPT.name).write_bytes(sealed_prompt.read_bytes())
    phone_study.OUT = args.cache
    phone_study.N = 300
    phone_study.review()


if __name__ == "__main__":
    main()
