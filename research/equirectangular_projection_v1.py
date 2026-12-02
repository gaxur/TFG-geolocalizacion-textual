"""Proyección CPU equirectangular 360 a perspectiva rectilínea."""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from PIL import Image

ALGORITHM_ID = "equirectangular-to-rectilinear-v1"
INTERPOLATION = "bilinear_horizontal_wrap_vertical_clamp"


def _rotation(yaw_deg: float, pitch_deg: float, roll_deg: float) -> np.ndarray:
    yaw, pitch, roll = map(math.radians, (yaw_deg, pitch_deg, roll_deg))
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cr, sr = math.cos(roll), math.sin(roll)
    yaw_m = np.array(((cy, 0.0, sy), (0.0, 1.0, 0.0), (-sy, 0.0, cy)), dtype=np.float64)
    pitch_m = np.array(((1.0, 0.0, 0.0), (0.0, cp, -sp), (0.0, sp, cp)), dtype=np.float64)
    roll_m = np.array(((cr, -sr, 0.0), (sr, cr, 0.0), (0.0, 0.0, 1.0)), dtype=np.float64)
    return yaw_m @ pitch_m @ roll_m


def sampling_coordinates(*, source_width: int, source_height: int, output_width: int, output_height: int, yaw_deg: float, pitch_deg: float, roll_deg: float, horizontal_fov_deg: float) -> tuple[np.ndarray, np.ndarray]:
    if source_width < 2 or source_height < 2 or output_width < 1 or output_height < 1:
        raise ValueError("dimensiones de proyección inválidas")
    if not 1.0 < horizontal_fov_deg < 179.0:
        raise ValueError("FOV horizontal inválido")
    tan_h = math.tan(math.radians(horizontal_fov_deg) / 2.0)
    tan_v = tan_h * output_height / output_width
    x = ((np.arange(output_width, dtype=np.float64) + 0.5) / output_width * 2.0 - 1.0) * tan_h
    y = (1.0 - (np.arange(output_height, dtype=np.float64) + 0.5) / output_height * 2.0) * tan_v
    xx, yy = np.meshgrid(x, y)
    rays = np.stack((xx, yy, np.ones_like(xx)), axis=-1)
    rays /= np.linalg.norm(rays, axis=-1, keepdims=True)
    rays = rays @ _rotation(yaw_deg, pitch_deg, roll_deg).T
    longitude = np.arctan2(rays[..., 0], rays[..., 2])
    latitude = np.arcsin(np.clip(rays[..., 1], -1.0, 1.0))
    source_x = ((longitude / (2.0 * math.pi) + 0.5) * source_width - 0.5) % source_width
    source_y = np.clip((0.5 - latitude / math.pi) * source_height - 0.5, 0.0, source_height - 1.0)
    return source_x, source_y


def _bilinear_wrap(pixels: np.ndarray, source_x: np.ndarray, source_y: np.ndarray) -> np.ndarray:
    height, width, _ = pixels.shape
    x0 = np.floor(source_x).astype(np.int64) % width
    x1 = (x0 + 1) % width
    y0 = np.floor(source_y).astype(np.int64)
    y1 = np.minimum(y0 + 1, height - 1)
    wx = (source_x - np.floor(source_x))[..., None]
    wy = (source_y - np.floor(source_y))[..., None]
    top = pixels[y0, x0] * (1.0 - wx) + pixels[y0, x1] * wx
    bottom = pixels[y1, x0] * (1.0 - wx) + pixels[y1, x1] * wx
    return top * (1.0 - wy) + bottom * wy


def project_rectilinear(image: Image.Image, *, yaw_deg: float, pitch_deg: float = 0.0, roll_deg: float = 0.0, horizontal_fov_deg: float = 90.0, output_width: int = 1024, output_height: int = 1024) -> Image.Image:
    rgb = np.asarray(image.convert("RGB"), dtype=np.float64)
    source_x, source_y = sampling_coordinates(source_width=rgb.shape[1], source_height=rgb.shape[0], output_width=output_width, output_height=output_height, yaw_deg=yaw_deg, pitch_deg=pitch_deg, roll_deg=roll_deg, horizontal_fov_deg=horizontal_fov_deg)
    output = np.clip(np.rint(_bilinear_wrap(rgb, source_x, source_y)), 0, 255).astype(np.uint8)
    return Image.fromarray(output, mode="RGB")


def provenance(*, yaw_deg: float, pitch_deg: float, roll_deg: float, horizontal_fov_deg: float, output_width: int, output_height: int) -> dict[str, Any]:
    return {"algorithm_id": ALGORITHM_ID, "projection_input": "equirectangular_360", "projection_output": "rectilinear_perspective", "yaw_deg": float(yaw_deg), "pitch_deg": float(pitch_deg), "roll_deg": float(roll_deg), "horizontal_fov_deg": float(horizontal_fov_deg), "output_resolution": [output_width, output_height], "interpolation": INTERPOLATION, "horizontal_boundary": "periodic_wrap", "vertical_boundary": "clamp", "pixel_center_sampling": True}
