"""A small supervised pixel classifier for a central spot outline."""
import cv2
import numpy as np

from grabcut_outline import central_component


def features(rgb):
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    height, width = lab.shape[:2]
    y, x = np.mgrid[:height, :width]
    y = (y - (height - 1) / 2) / height
    x = (x - (width - 1) / 2) / width
    radius = np.hypot(y, x)
    skin = (radius > .33) & (rgb.mean(axis=2) > 35)
    reference = np.median(lab[skin], axis=0) if skin.any() else np.median(lab.reshape(-1, 3), axis=0)
    small = cv2.GaussianBlur(lab, (0, 0), 1.2)
    broad = cv2.GaussianBlur(lab, (0, 0), 3.2)
    image = np.dstack((small - reference, broad - reference, small - broad, radius, abs(x), abs(y)))
    return np.ascontiguousarray(image.reshape(height * width, -1), dtype=np.float32)


def fit(records, seed):
    random = np.random.default_rng(seed)
    samples, labels = [], []
    for data, mask in records:
        for value in (0, 1):
            matches = np.flatnonzero(mask.ravel() == bool(value))
            chosen = random.choice(matches, min(220, len(matches)), replace=False)
            samples.append(data[chosen])
            labels.append(np.full(len(chosen), value, dtype=np.int32))
    model = cv2.ml.RTrees_create()
    model.setMaxDepth(12)
    model.setMinSampleCount(18)
    model.setActiveVarCount(4)
    model.setTermCriteria((cv2.TERM_CRITERIA_MAX_ITER, 32, 0))
    cv2.setRNGSeed(seed)
    if not model.train(np.concatenate(samples), cv2.ml.ROW_SAMPLE, np.concatenate(labels)):
        raise RuntimeError("Random forest could not be trained")
    return model


def filled(mask):
    padded = np.pad(mask.astype(np.uint8), 1)
    cv2.floodFill(padded, None, (0, 0), 2)
    return padded[1:-1, 1:-1] != 2


def predict(model, data, shape):
    votes = model.getVotes(data, 0)
    labels, counts = votes[0], votes[1:]
    probability = (counts[:, np.flatnonzero(labels == 1)[0]] / counts.sum(axis=1)).reshape(shape)
    center = tuple(n // 2 for n in shape)
    loose, mask, strict = (filled(central_component(probability >= threshold, center))
                          for threshold in (.40, .50, .60))
    union = (loose | strict).sum()
    reasons = []
    if not union or (loose & strict).sum() / union < .70:
        reasons.append("outline unstable across probability cutoffs")
    if not .006 < mask.mean() < .65:
        reasons.append("implausible area")
    if mask[0].any() or mask[-1].any() or mask[:, 0].any() or mask[:, -1].any():
        reasons.append("outline touches frame")
    return mask, reasons
