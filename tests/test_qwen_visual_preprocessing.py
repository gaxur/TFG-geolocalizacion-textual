from src.tfg_phase0.qwen_visual_feature_cache import reuse_qwen3_vl_preprocessing


def test_single_nested_image_reuses_preprocessing_without_sharing_the_mapping():
    class Result(dict):
        def __init__(self, data):
            super().__init__(data)

    class Processor:
        def preprocess(self, images, **options):
            return Result({"pixels": images, "options": options})

    processor, image, different_image = Processor(), object(), object()
    with reuse_qwen3_vl_preprocessing(processor, image) as counts:
        pixels = processor.preprocess([[image]], return_tensors="pt")
        pixels.pop("options")
        same = processor.preprocess([[image]], return_tensors="pt")
        assert same["options"] == {"return_tensors": "pt"}
        processor.preprocess([[image, different_image]], return_tensors="pt")
        processor.preprocess([[different_image]], return_tensors="pt")
        processor.preprocess([[image]], return_tensors="np")
        assert counts == {"computed": 4, "reused": 1}
    assert "preprocess" not in vars(processor)
