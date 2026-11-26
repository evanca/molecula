"""Evaluate the frozen direct image checkpoint on expert PH² asymmetry labels."""
import argparse
from pathlib import Path

import torch

from learn_archive import grade, infer, network, pixels
from study import ROOT, read, save, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weights", type=Path)
    parser.add_argument("ph2", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(4)
    evidence = ROOT / "direct-archive-results.json"
    run = read(evidence)
    if sha(args.weights) != run["weightsSha256"]:
        raise ValueError("Checkpoint differs from the frozen archive run")
    model = network()
    model.load_state_dict(torch.load(args.weights, weights_only=True))
    rows = read(ROOT / "ph2-mask-audit.json")["photos"]
    images = {p.stem: p for p in args.ph2.rglob("IMD*_Dermoscopic_Image/IMD*.bmp")}
    inputs = []
    for row in rows:
        path = images[row["id"]]
        if sha(path) != row["imageSha256"]:
            raise ValueError("PH² input photo changed")
        inputs.append(pixels(path))
    result = grade([row["id"] for row in rows], ["yes" if row["grade"] else "no" for row in rows],
                   infer(model.eval(), torch.stack(inputs)), run["threshold"])
    save(ROOT / "direct-archive-ph2-results.json", {"archiveRunSha256": sha(evidence), **result})


if __name__ == "__main__":
    main()
