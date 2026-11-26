"""Export the same prompt model to ONNX and prepare two parity fixtures."""
import argparse
from pathlib import Path
import sys

import numpy as np
from PIL import Image
import torch

from study import PRIOR, ROOT, load, sha


class Model(torch.nn.Module):
    def __init__(self, model, onnx_prompt):
        super().__init__()
        self.model = model
        self.onnx_prompt = onnx_prompt

    def forward(self, image, point):
        embeddings = self.model.image_encoder(image)
        coords = torch.cat([point, torch.zeros_like(point)], dim=1)
        labels = torch.ones_like(coords[..., 0]) * torch.tensor([[1.0, -1.0]])
        sparse = self.onnx_prompt._embed_points(coords, labels)
        dense = self.model.prompt_encoder.no_mask_embed.weight.reshape(1, -1, 1, 1).expand(1, -1, 64, 64)
        masks, scores = self.model.mask_decoder.predict_masks(
            image_embeddings=embeddings, image_pe=self.model.prompt_encoder.get_dense_pe(),
            sparse_prompt_embeddings=sparse, dense_prompt_embeddings=dense,
        )
        return masks[:, 1:], scores[:, 1:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.source))
    from mobile_sam import sam_model_registry
    from mobile_sam.utils.onnx import SamOnnxModel
    from mobile_sam.utils.transforms import ResizeLongestSide

    protocol = load(ROOT / "protocol.json")
    checkpoint = args.source / "weights" / protocol["checkpoint"]["file"]
    if sha(checkpoint) != protocol["checkpoint"]["sha256"]:
        raise ValueError("Unexpected checkpoint")
    torch.set_num_threads(4)
    model = sam_model_registry["vit_t"](checkpoint=str(checkpoint)).eval()
    transform = ResizeLongestSide(model.image_encoder.img_size)
    args.output.mkdir(parents=True, exist_ok=True)
    with torch.no_grad():
        for case in (1, 8):
            row = protocol["images"][case - 1]
            path = PRIOR / row["file"]
            if sha(path) != row["sha256"]:
                raise ValueError("Unexpected image")
            with Image.open(path) as photo:
                raw = np.asarray(photo.convert("RGB"))
            resized = transform.apply_image(raw)
            tensor = torch.as_tensor(resized).permute(2, 0, 1).contiguous()[None]
            image = model.preprocess(tensor)
            point = transform.apply_coords(np.array([row["tap"]]), raw.shape[:2])
            point = torch.as_tensor(point, dtype=torch.float32)[None]
            image.numpy().tofile(args.output / f"case-{case}-image.bin")
            point.numpy().tofile(args.output / f"case-{case}-point.bin")
            if case == 1:
                prompt = SamOnnxModel(model, return_single_mask=False)
                torch.onnx.export(Model(model, prompt).eval(), (image, point), args.output / "mobilesam.onnx",
                                  input_names=["image", "point"], output_names=["masks", "scores"],
                                  opset_version=17, dynamo=False)


if __name__ == "__main__":
    main()
