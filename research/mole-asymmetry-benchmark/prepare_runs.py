"""Seal both offline call plans and prepare two anonymous outline review orders."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
SHAPE = ROOT.parent / "asymmetry-outline-validation"
sys.path.insert(0, str(SHAPE))
import phone_study
from study import read, save, sha


def main():
    arms = read(ROOT / "arms.json")
    cohort_path = ROOT / "cohort.json"
    asset_path = ROOT / "assets.json"
    cohort, assets = read(cohort_path), read(asset_path)
    assert assets["cohortSha256"] == sha(cohort_path)
    assert sha(ROOT / "arms.json") == cohort["preselectionHashes"]["arms.json"]
    assert sha(phone_study.PROMPT) == arms["reviewPromptSha256"]
    names = [spot["primary"] for group in cohort["cohorts"].values() for spot in group["spots"]]
    by_name = {asset["name"]: asset for asset in assets["photos"]}
    for name in names:
        assert sha(ROOT / "images" / name) == by_name[name]["preparedSha256"], name
    images = {name: {"file": f"{ROOT.name}/images/{name}", "sha256": by_name[name]["preparedSha256"]}
              for name in names}
    assert len(images) == len(names) == 163
    plan_hashes = {}
    for model, template in arms["builtinTemplates"].items():
        plan = ROOT / f"{model}-plan.json"
        calls = [{
            **template, "imageId": name,
            "parts": [{"image": name} if "image" in part else part for part in template["parts"]],
        } for name in names]
        with plan.open("x") as stream:
            json.dump({"images": images, "options": arms["builtinOptions"], "calls": calls},
                      stream, indent=2)
            stream.write("\n")
        plan_hashes[plan.name] = sha(plan)
    phone_study.OUT = ROOT
    passes = {str(wave): phone_study.make_sheets([{"name": name} for name in names], wave)
              for wave in (1, 2)}
    for info in passes.values():
        info["sheets"] = dict(sorted(info["sheets"].items(),
                              key=lambda item: int(Path(item[0]).stem.rsplit("-", 1)[1])))
    save(ROOT / "outline-review-plan.json", {
        "cohortSha256": sha(cohort_path), "assetsSha256": sha(asset_path), "builtinPlanHashes": plan_hashes,
        "promptSha256": arms["reviewPromptSha256"], "passes": passes,
    })


if __name__ == "__main__":
    main()
