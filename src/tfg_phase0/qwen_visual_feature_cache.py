"""Reutilización de una codificación visual dentro del mismo worker."""

from contextlib import contextmanager
from hashlib import sha256


@contextmanager
def reuse_qwen3_vl_image_features(backbone, *, identity=None, device="cpu"):
    """Limita la caché a una foto, un modelo y tensores de entrada idénticos."""
    import torch

    original = backbone.get_image_features
    cached = None
    counts = {"vision_computed": 0, "vision_reused": 0}
    if identity is not None:
        counts.update(identity=identity, encodings=[])

    def fingerprint(tensors):
        digest = sha256()
        for tensor in tensors:
            digest.update(repr((tuple(tensor.shape), str(tensor.dtype))).encode())
            digest.update(memoryview(tensor.detach().contiguous().view(torch.uint8).cpu().numpy()))
        return digest.hexdigest()

    def get_image_features(pixel_values, image_grid_thw=None, **options):
        nonlocal cached
        reusable = (not backbone.training and torch.is_inference_mode_enabled()
                    and isinstance(pixel_values, torch.Tensor) and pixel_values.device.type == device
                    and isinstance(image_grid_thw, torch.Tensor) and image_grid_thw.device == pixel_values.device
                    and image_grid_thw.shape == (1, 3)
                    and options == {"return_dict": True, "use_cache": True})
        if reusable and cached is not None:
            pixels, grid, features = cached
            if (pixels.dtype == pixel_values.dtype and grid.dtype == image_grid_thw.dtype
                    and torch.equal(pixels, pixel_values) and torch.equal(grid, image_grid_thw)):
                counts["vision_reused"] += 1
                return features
        features = original(pixel_values, image_grid_thw, **options)
        counts["vision_computed"] += 1
        if reusable:
            cached = (pixel_values.clone(), image_grid_thw.clone(), features)
            if identity is not None:
                embeddings = (*features.pooler_output, *(features.deepstack_features or ()))
                counts["encodings"].append({
                    "input_sha256": fingerprint((pixel_values, image_grid_thw)),
                    "embeddings_sha256": fingerprint(embeddings),
                    "grid_thw": image_grid_thw.tolist(),
                    "pixel_dtype": str(pixel_values.dtype),
                    "embedding_dtype": str(embeddings[0].dtype),
                })
        else:
            cached = None
        return features

    previous = vars(backbone).get("get_image_features")
    backbone.get_image_features = get_image_features
    try:
        yield counts
    finally:
        cached = None
        if previous is None:
            del backbone.get_image_features
        else:
            backbone.get_image_features = previous


@contextmanager
def reuse_qwen3_vl_preprocessing(image_processor, image):
    """Reutiliza el resultado visual de la misma imagen RGB y los mismos argumentos."""
    preprocess = image_processor.preprocess
    previous = vars(image_processor).get("preprocess")
    cached_options = cached_output = None
    counts = {"computed": 0, "reused": 0}

    def process(images, *args, **options):
        nonlocal cached_options, cached_output
        # La plantilla agrupa las imágenes primero por conversación y luego por lote.
        selected = images
        while isinstance(selected, (list, tuple)) and len(selected) == 1:
            selected = selected[0]
        if selected is image and not args and cached_output is not None and options == cached_options:
            counts["reused"] += 1
            return type(cached_output)(data=dict(cached_output))
        output = preprocess(images, *args, **options)
        counts["computed"] += 1
        if selected is image and not args:
            cached_options, cached_output = options, type(output)(data=dict(output))
        return output

    image_processor.preprocess = process
    try:
        yield counts
    finally:
        if previous is None:
            del image_processor.preprocess
        else:
            image_processor.preprocess = previous
