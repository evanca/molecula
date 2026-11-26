"""Run pinned MobileSAM weights on the Mac CPU with network access denied."""
import argparse
import platform
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

from study import PRIOR, ROOT, load, save, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    protocol_path = ROOT / "protocol.json"
    protocol = load(protocol_path)
    tap_notes = ROOT / "tap-notes.json"
    notes_hash = sha(tap_notes)
    checkpoint = args.source / "weights" / protocol["checkpoint"]["file"]
    if sha(checkpoint) != protocol["checkpoint"]["sha256"]:
        raise ValueError("Checkpoint hash does not match the frozen protocol")
    events = []

    def audit(name, details):
        if name.startswith("socket."):
            events.append(name)
            raise PermissionError(f"Socket blocked by the inference audit hook ({name})")

    sys.addaudithook(audit)
    import torch
    import torchvision
    import timm
    sys.path.insert(0, str(args.source))
    from mobile_sam import SamPredictor, sam_model_registry

    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    start = time.perf_counter()
    model = sam_model_registry["vit_t"](checkpoint=str(checkpoint)).eval()
    predictor = SamPredictor(model)
    load_ms = (time.perf_counter() - start) * 1e3
    output = ROOT / "masks"
    output.mkdir(exist_ok=True)
    rows = []
    with torch.inference_mode():
        for item in protocol["images"]:
            image_id = item["imageId"]
            path = (PRIOR / item["file"]).resolve()
            if sha(path) != item["sha256"]:
                raise ValueError(f"Source file hash differs: {image_id}")
            with Image.open(path) as photo:
                image = np.asarray(photo.convert("RGB"))
            row = {"case": item["case"], "imageId": image_id}
            try:
                start = time.perf_counter()
                predictor.set_image(image)
                encoded = time.perf_counter()
                masks, scores, _ = predictor.predict(
                    point_coords=np.array([item["tap"]]), point_labels=np.array([1]),
                    multimask_output=True,
                )
                done = time.perf_counter()
                selected = int(scores.argmax())
                mask = output / f"{image_id}.png"
                Image.fromarray(masks[selected].astype(np.uint8) * 255).save(mask)
                row.update(mask=f"masks/{mask.name}", sha256=sha(mask), selected=selected,
                           scores=scores.tolist(), encoderMs=(encoded - start) * 1e3,
                           decoderMs=(done - encoded) * 1e3,
                           pixels=int(masks[selected].sum()),
                           tapInside=bool(masks[selected][item["tap"][1], item["tap"][0]]))
            except Exception as error:
                row["failure"] = f"{type(error).__name__}: {error}"
            rows.append(row)
            print(row["case"], row.get("failure", row.get("pixels")), flush=True)
    save("inference.json", {
        "runtime": {"device": "Apple Silicon CPU", "platform": platform.platform(),
                    "python": platform.python_version(), "torch": torch.__version__,
                    "torchvision": torchvision.__version__, "timm": timm.__version__,
                    "threads": 4, "modelLoadMs": load_ms},
        "protocolSha256": sha(protocol_path), "tapNotesSha256": notes_hash,
        "blockedSocketEvents": events, "cases": rows,
    })


if __name__ == "__main__":
    main()
