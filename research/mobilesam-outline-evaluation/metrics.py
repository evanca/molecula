"""Mask overlap and original-pixel contour agreement."""
import numpy as np


def boundary(mask):
    padded = np.pad(mask, 1)
    interior = (padded[:-2, 1:-1] & padded[2:, 1:-1]
                & padded[1:-1, :-2] & padded[1:-1, 2:])
    return mask & ~interior


def within_two_pixels(edge):
    padded = np.pad(edge, 2)
    height, width = edge.shape
    return np.logical_or.reduce([
        padded[y:y + height, x:x + width]
        for y in range(5) for x in range(5)
        if (x - 2) ** 2 + (y - 2) ** 2 <= 4
    ])


def compare(mask, reference):
    if mask.shape != reference.shape or not reference.any():
        raise ValueError("Invalid comparison mask dimensions or empty reference")
    iou = (mask & reference).sum() / (mask | reference).sum()
    first, second = boundary(mask), boundary(reference)
    if not first.any():
        return {"iou": float(iou), "boundaryF1": 0.0}
    precision = (first & within_two_pixels(second)).sum() / first.sum()
    recall = (second & within_two_pixels(first)).sum() / second.sum()
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"iou": float(iou), "boundaryF1": float(f1)}
