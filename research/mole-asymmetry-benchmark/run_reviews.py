"""Run the frozen blind outline reviews over public contact sheets."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "asymmetry-outline-validation"))
import phone_study
from study import read, sha


def main():
    plan = read(ROOT / "outline-review-plan.json")
    assert sha(ROOT / "cohort.json") == plan["cohortSha256"]
    assert sha(phone_study.PROMPT) == plan["promptSha256"]
    phone_study.OUT = ROOT
    phone_study.N = 163
    # The existing runner reads its plan from protocol.json.
    protocol = ROOT / "protocol.json"
    protocol.write_bytes((ROOT / "outline-review-plan.json").read_bytes())
    try:
        phone_study.review()
    finally:
        protocol.unlink()


if __name__ == "__main__":
    main()
