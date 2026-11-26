"""Find the best-fitting perpendicular reflection axes through the mask centroid."""
import numpy as np


def reflected_loss(mask, coordinates, centered, normal):
    reflected = coordinates - 2 * (centered @ normal)[:, None] * normal
    lower = np.floor(reflected).astype(int)
    fractions = reflected - lower
    overlap = 0.0
    for y, x in ((0, 0), (0, 1), (1, 0), (1, 1)):
        indices = lower + (y, x)
        valid = ((indices >= 0) & (indices < mask.shape)).all(axis=1)
        weights = (fractions[:, 0] if y else 1 - fractions[:, 0]) * (
            fractions[:, 1] if x else 1 - fractions[:, 1]
        )
        overlap += weights[valid][mask[tuple(indices[valid].T)]].sum()
    return 1 - overlap / len(coordinates)


def orthogonal_loss(mask):
    coordinates = np.argwhere(mask).astype(float)
    if not len(coordinates):
        raise ValueError("An outline with foreground pixels is required")
    centered = coordinates - coordinates.mean(axis=0)
    scores = []
    for degrees in range(90):
        angle = np.deg2rad(degrees)
        first = np.array([np.cos(angle), np.sin(angle)])
        second = np.array([-first[1], first[0]])
        scores.append(max(reflected_loss(mask, coordinates, centered, first),
                          reflected_loss(mask, coordinates, centered, second)))
    angle = int(np.argmin(scores))
    _, axes = np.linalg.eigh(centered.T @ centered)
    fixed = max(reflected_loss(mask, coordinates, centered, normal) for normal in axes.T)
    return {"loss": float(scores[angle]), "angleDegrees": angle, "fixedAxesBilinearLoss": float(fixed)}
