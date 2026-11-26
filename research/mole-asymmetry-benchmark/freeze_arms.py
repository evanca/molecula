"""Freeze benchmark arms and an exported full-photo ridge head before selection."""

import argparse
from pathlib import Path
import sys

import torch

ROOT = Path(__file__).resolve().parent
SHAPE = ROOT.parent / "asymmetry-outline-validation"
sys.path.insert(0, str(SHAPE))
from adapt_phone_heads import fitted_logits
from evaluate_full_frame_stability import COHORTS, views
from study import read, save, sha
from train_joint_labels import data, vector

ORIGINAL = ROOT.parent / "nano-observation-benchmark"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("metadata", "weights", "bundle"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    output = ROOT / "arms.json"
    if output.exists():
        raise FileExistsError(output)
    torch.set_num_threads(4)
    rows, images = data(args.metadata)
    train = [i for i, row in enumerate(rows) if row["answer"]]
    variants = [vector(image, args.weights)[train] for _, image in views(images)]
    x = torch.cat(variants)
    labels = torch.tensor([float(rows[i]["answer"] == "yes") for i in train]).repeat(len(variants))

    # The existing head is affine in its input features. Probe its intercept and
    # one basis vector per feature, then verify the export on actual image features.
    probes = torch.cat([torch.zeros(1, x.shape[1]), torch.eye(x.shape[1]), x])
    bias, *responses = fitted_logits(x, labels, probes)
    dimension = x.shape[1]
    coefficients = torch.tensor(responses[:dimension]) - bias
    predicted = x @ coefficients + bias
    reference = torch.tensor(responses[dimension:])
    torch.testing.assert_close(predicted, reference, rtol=0, atol=0.0001)
    assert torch.equal(predicted >= 0, reference >= 0)
    head = ROOT / "shape-head.json"
    save(head, {"intercept": bias, "coefficients": coefficients.tolist()})

    source = ORIGINAL / "phone-plan.json"
    existing = read(source)
    templates = {}
    for arm, name in ((3, "gemma4"), (1, "v3Nano")):
        call = next(row for row in existing["calls"] if row["arm"] == arm)
        templates[name] = {
            "arm": arm, "parts": [{"image": "{image}"} if "image" in p else p for p in call["parts"]],
            "constraint": call["constraint"],
        }
    save(output, {
        "issue": 59, "shapeTraining": "Full-image archive CNN and MobileNetV3 Small features; ridge head fit on all agreed development originals and the predefined framing variants.",
        "shapeWeights": {name: sha(args.weights / name) for name in (
            "direct-archive.pt", "mobilenet_v3_small-047dcff4.pth"
        )},
        "shapeHeadSha256": sha(head),
        "shapeSourceHashes": {name: sha(SHAPE / name) for name in (
            "learn_archive.py", "learn_transfer_backbone.py", "adapt_phone_heads.py",
            "evaluate_full_frame_stability.py", "train_joint_labels.py",
        )},
        "shapeTrainingHashes": {name: sha(SHAPE / name / "results.json") for name in COHORTS},
        "builtinComponents": {"gemma4": "gemma4_component 2026.11.3.1140",
                              "v3Nano": "nano_v3_gpu_component 2025.8.8.1141"},
        "builtinOptions": existing["options"], "builtinTemplates": templates,
        "builtinSourceSha256": sha(source),
        "bundleSha256": sha(args.bundle),
        "runnerSha256": sha(ORIGINAL / "run.py"),
        "scoreSha256": sha(ORIGINAL / "score.py"),
        "reviewPromptSha256": sha(SHAPE / "review-prompt.txt"),
        "comparison": {"minimumPerClass": 8, "balancedAccuracy": 0.7,
                       "mustBeatMajorityCorrect": True, "abstentionsCountAsMisses": True},
    })


if __name__ == "__main__":
    main()
