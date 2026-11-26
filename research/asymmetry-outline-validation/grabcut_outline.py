"""Estimate a central spot with color-based GrabCut and reject unstable outlines."""
import cv2
import numpy as np


def central_component(mask, center):
    count, labels, stats, centroids = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    if count == 1:
        return np.zeros_like(mask, dtype=bool)
    touching = labels[center]
    if touching:
        return labels == touching
    vicinity = np.linalg.norm(centroids[1:] - center[::-1], axis=1)
    return labels == 1 + int(np.argmin(vicinity / np.sqrt(stats[1:, cv2.CC_STAT_AREA])))


def segment(rgb):
    height, width = rgb.shape[:2]
    center = (height // 2, width // 2)
    rows, columns = np.mgrid[:height, :width]
    radius = np.hypot((rows - center[0]) / height, (columns - center[1]) / width)
    green = cv2.GaussianBlur(rgb[:, :, 1], (0, 0), 1.2).astype(float)
    valid = rgb.mean(axis=2) > 35
    ring = (radius > .33) & valid
    central = (radius < .22) & valid
    if ring.sum() < 16 or central.sum() < 16:
        return None, ["insufficient visible central spot or surrounding skin"]
    design = np.stack([np.ones_like(radius), rows / height, columns / width], axis=-1)
    fit = np.linalg.lstsq(design[ring], green[ring], rcond=None)[0]
    contrast = design @ fit - green
    peak = float(np.percentile(contrast[central], 95))
    if peak < 12:
        return None, ["weak contrast"]
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    masks = []
    for fraction in (.38, .58):
        labels = np.full(radius.shape, cv2.GC_PR_BGD, dtype=np.uint8)
        labels[(contrast > max(3, peak * .25)) & (radius < .34)] = cv2.GC_PR_FGD
        seeds = central_component(central & (contrast >= peak * fraction), center)
        if seeds.sum() < 5:
            return None, ["too few central foreground seeds"]
        labels[seeds] = cv2.GC_FGD
        labels[(radius > .40) | ~valid] = cv2.GC_BGD
        cv2.setRNGSeed(57)
        cv2.grabCut(bgr, labels, None, None, None, 3, cv2.GC_INIT_WITH_MASK)
        mask = central_component((labels == cv2.GC_FGD) | (labels == cv2.GC_PR_FGD), center)
        masks.append(mask)
    loose, strict = masks
    reasons = []
    union = (loose | strict).sum()
    if not union or (loose & strict).sum() / union < .72:
        reasons.append("outline unstable across seed strengths")
    if not .006 < strict.mean() < .35:
        reasons.append("implausible area")
    if strict[0].any() or strict[-1].any() or strict[:, 0].any() or strict[:, -1].any():
        reasons.append("outline touches frame")
    return strict, reasons
