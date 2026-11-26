"""Deterministic twins formed from the existing contrast mask and image pixels."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter


def contrast_extract(path):
    if "silhouette" not in sys.modules:
        root = Path(__file__).resolve().parent.parent / "nano-outline-evaluation"
        sys.path.insert(0, str(root))
    from silhouette import extract
    return extract(path)


def symmetric_twin(pixels, mask, axis, skin):
    coords = np.argwhere(mask)
    center = coords.mean(axis=0)
    centered = coords - center
    _, vectors = np.linalg.eigh(centered.T @ centered)
    normal = vectors[:, axis]
    grid = np.moveaxis(np.indices(mask.shape), 0, -1)
    distance = (grid - center) @ normal
    reflect = np.rint(grid - 2 * distance[..., None] * normal).astype(int)
    inside = ((reflect >= 0) & (reflect < mask.shape)).all(axis=-1)
    reflected_mask = np.zeros_like(mask)
    reflected_mask[inside] = mask[tuple(reflect[inside].T)]
    replacement = distance < -1e-6
    output = pixels.copy()
    output[replacement & mask & ~reflected_mask] = skin
    copied = replacement & reflected_mask
    output[copied] = pixels[tuple(reflect[copied].T)]
    return output


def edge_twin(pixels, mask, skin):
    # Keep the gross contour by using a short, area-preserving blur of the mask.
    radius = max(0.8, min(2.0, np.sqrt(mask.sum() / np.pi) * 0.09))
    blurred = np.asarray(Image.fromarray(mask.astype(np.uint8) * 255).filter(
        ImageFilter.GaussianBlur(radius)
    ))
    smooth = blurred >= 128
    output = pixels.copy()
    output[mask & ~smooth] = skin
    added = np.argwhere(smooth & ~mask)
    if len(added):
        source = np.argwhere(mask)
        for y, x in added:
            nearest = source[((source - (y, x)) ** 2).sum(axis=1).argmin()]
            output[y, x] = pixels[tuple(nearest)]
    return output


def real_twins(path, questions):
    quality, mask = contrast_extract(path)
    if not quality["automaticUsable"]:
        return None, quality["automaticRejectReasons"]
    with Image.open(path) as photo:
        pixels = np.array(photo.convert("RGB"))
    edge = np.asarray(Image.fromarray(mask.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(7))) > 0
    background = pixels[edge & ~mask]
    if not len(background):
        return None, ["no nearby skin sample"]
    skin = np.rint(np.median(background, axis=0)).astype(np.uint8)
    variants = {}
    if "asymmetry" in questions:
        variants["asymmetry"] = [symmetric_twin(pixels, mask, axis, skin) for axis in (0, 1)]
    if "border" in questions:
        variants["border"] = [edge_twin(pixels, mask, skin)]
    if "color" in questions:
        solid = pixels.copy()
        solid[mask] = np.rint(pixels[mask].mean(axis=0)).astype(np.uint8)
        variants["color"] = [solid]
    return (Image.fromarray(pixels), {q: [Image.fromarray(x) for x in xs] for q, xs in variants.items()}), []
