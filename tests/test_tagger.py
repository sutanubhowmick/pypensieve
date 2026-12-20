import os
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw

from pypensieve.tagger import Tagger, clip_input, load_tags, ram_input


def test_tags():
    names, limits = load_tags()
    assert len(names) == len(set(names)) == len(limits) == 4585
    assert "beach" in names
    assert 0 < limits.min() < limits.max() == 1  # 1 switches a tag off


@pytest.mark.parametrize(
    "size", [(640, 480), (480, 640), (224, 224), (5000, 30), (30, 5000), (1, 1)]
)
def test_input_shapes(size):
    photo = Image.new("RGB", size, "white")
    assert ram_input(photo).shape == (1, 3, 384, 384)
    assert clip_input(photo).shape == (1, 3, 224, 224)
    assert ram_input(photo).dtype == clip_input(photo).dtype == np.float32


def test_clip_sees_the_middle():
    photo = Image.new("RGB", (672, 224), "black")
    photo.paste("white", (224, 0, 448, 224))
    middle = clip_input(photo)
    assert np.allclose(middle, clip_input(Image.new("RGB", (224, 224), "white")), atol=0.1)


MODELS = os.environ.get("PENSIEVE_MODELS")  # the folder with the real models


@pytest.mark.skipif(not MODELS, reason="needs the real models (1.3 GB)")
def test_real_models():
    """The same drawing must get the same answer on every system."""
    photo = Image.new("RGB", (640, 480), "skyblue")
    draw = ImageDraw.Draw(photo)
    draw.rectangle((0, 300, 640, 480), fill="forestgreen")
    draw.ellipse((480, 40, 580, 140), fill="yellow")
    draw.rectangle((200, 200, 400, 380), fill="firebrick")
    draw.polygon([(180, 200), (300, 100), (420, 200)], fill="saddlebrown")
    tagger = Tagger(Path(MODELS))
    scores, vector = tagger.look(photo)
    found = {tagger.tags[i] for i in np.flatnonzero(scores > tagger.limits)}
    expected = np.load(Path(__file__).with_name("expected.npz"))
    assert np.abs(scores - expected["scores"]).max() < 0.05
    assert vector @ expected["vector"] > 0.999
    assert "house" in found
