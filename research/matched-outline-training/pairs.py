"""Render two outlines with shared texture, pose, lighting, and background."""

import torch
from torch.nn import functional as F


def make_pairs(images, generator):
    count = len(images)
    params = torch.rand((count, 12), generator=generator)
    h = images.shape[-1]
    axis = torch.linspace(-1, 1, h)
    y, x = torch.meshgrid(axis, axis, indexing="ij")
    x = x[None] - (params[:, 0, None, None] - .5) * .64
    y = y[None] - (params[:, 1, None, None] - .5) * .64
    angle = params[:, 2, None, None] * (2 * torch.pi)
    size = .18 + .33 * params[:, 3, None, None]
    aspect = .60 + .40 * params[:, 4, None, None]
    u = (x * angle.cos() + y * angle.sin()) / size
    v = (-x * angle.sin() + y * angle.cos()) / (size * aspect)
    radius = torch.hypot(u, v)
    theta = torch.atan2(v, u)
    # Match the mean squared radial extent, which controls silhouette area.
    symmetric = 1 + .08 * params[:, 5, None, None] * (4 * theta).cos()
    strength = .25 + .25 * params[:, 6, None, None]
    phase = params[:, 7, None, None] * (2 * torch.pi)
    asymmetric = (symmetric + strength * (3 * theta + phase).cos()) / (
        1 + .5 * strength.square()
    ).sqrt()

    # Both images use the same source context and spatial pigment field.
    context = F.interpolate(images[:, :, :h // 3, :h // 3], size=(h, h),
                            mode="bilinear", align_corners=False)
    contrast = .22 + .60 * params[:, 8:11, None, None]
    texture = (8 * u + phase).sin() * (7 * v).cos()
    pigment = context - contrast * (1 + .14 * texture[:, None])
    edge = .045 + .12 * params[:, 11, None, None]
    return tuple((context + ((boundary - radius) / edge).sigmoid()[:, None]
                  * (pigment - context)).clamp(-1, 1) for boundary in (symmetric, asymmetric))
