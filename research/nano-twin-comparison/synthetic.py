"""Ten balanced, analytic spot pairs per trait with controlled geometry."""
import math

import numpy as np
from PIL import Image

QUESTIONS = ("asymmetry", "border", "color")


def examples():
    grid_y, grid_x = np.mgrid[-64:64, -64:64] + 0.5
    for question in QUESTIONS:
        for index in range(10):
            scale = 22 + index % 5 * 2
            angle = index * math.pi / 12
            x = grid_x * math.cos(angle) + grid_y * math.sin(angle)
            y = grid_y * math.cos(angle) - grid_x * math.sin(angle)
            a = x / (scale * 1.28)
            b = y / scale
            theta = np.arctan2(b, a)
            distance = np.hypot(a, b)
            skin = np.array((222, 177, 143), np.uint8)
            spot = np.array((111, 63 + index * 3, 47), np.uint8)
            ideal = np.full((128, 128, 3), skin, dtype=np.uint8)
            ideal[distance <= 1] = spot
            original = ideal.copy()
            if index >= 5 and question == "color":
                original[(distance <= 1) & (x > 0)] = spot.astype(int) + (42, 30, 23)
            if index >= 5 and question != "color":
                power = (1 + 0.23 * np.sin(7 * theta)) if question == "border" else (
                    1 + 0.34 * np.maximum(np.cos(theta - 0.7), 0)**7
                )
                original[:] = skin
                original[distance <= power] = spot
            # For analytic negative controls removal of an absent trait is identity.
            control = "identical" if index < 2 else "trait_already_absent" if index < 5 else None
            yield question, index, Image.fromarray(original), Image.fromarray(ideal), (
                "same" if index < 5 else "different"
            ), control
