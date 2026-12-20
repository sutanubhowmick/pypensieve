"""Run the two models on a photo."""

from functools import cached_property
from importlib.resources import files

import numpy as np
import onnxruntime as ort
from PIL import Image

# Each model was trained with its own average colour and spread.
RAM_MEAN, RAM_STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)
CLIP_MEAN = (0.48145466, 0.4578275, 0.40821073)
CLIP_STD = (0.26862954, 0.26130258, 0.27577711)


def load_tags():
    """The names of the 4,585 tags, and the score above which a photo has the tag."""
    text = files("pypensieve").joinpath("tags.tsv").read_text(encoding="utf-8")
    names, limits = zip(*(line.split("\t") for line in text.splitlines()), strict=True)
    return list(names), np.array(limits, np.float32)


def ram_input(photo):
    """RAM++ sees the whole photo, squeezed into a square."""
    return to_numbers(photo.resize((384, 384), Image.Resampling.BILINEAR), RAM_MEAN, RAM_STD)


def clip_input(photo):
    """CLIP sees the square in the middle of the photo."""
    width, height = photo.size
    short = min(width, height)
    size = (int(224 * width / short), int(224 * height / short))
    left, top = round((size[0] - 224) / 2), round((size[1] - 224) / 2)
    photo = photo.resize(size, Image.Resampling.BICUBIC)
    return to_numbers(photo.crop((left, top, left + 224, top + 224)), CLIP_MEAN, CLIP_STD)


def to_numbers(photo, mean, std):
    pixels = np.asarray(photo, np.float32) / 255
    pixels = (pixels - np.array(mean, np.float32)) / np.array(std, np.float32)
    return pixels.transpose(2, 0, 1)[None]  # colours first, and a list of one photo


class Tagger:
    NAME = "RAM++ swin_large_14m 8-bit, CLIP ViT-B/16"

    def __init__(self, folder):
        ort.disable_telemetry_events()  # Pensieve sends nothing anywhere
        self.folder = folder
        self.tags, self.limits = load_tags()

    @cached_property  # loaded when first used: searching by photo needs only RAM++
    def ram(self):
        return self.load("ram_plus.onnx")

    @cached_property
    def clip(self):
        return self.load("clip_image.onnx")

    def load(self, name):
        return ort.InferenceSession(self.folder / name, providers=["CPUExecutionProvider"])

    def tag_scores(self, photo):
        return self.ram.run(None, {"image": ram_input(photo)})[0][0]

    def look(self, photo):
        """The score of every tag, and the CLIP vector (length 1)."""
        vector = self.clip.run(None, {"image": clip_input(photo)})[0][0]
        return self.tag_scores(photo), vector / np.linalg.norm(vector)
