"""Turn a caption into a CLIP vector and into RAM++ tags.

The splitting rules follow OpenAI's CLIP tokenizer (MIT license, see NOTICE),
https://github.com/openai/CLIP
"""

import gzip
import html
import re
from functools import cached_property
from importlib.resources import files

import ftfy
import numpy as np
import onnxruntime as ort
import regex

from pypensieve.tagger import load_tags

LENGTH = 77  # CLIP always reads 77 tokens
MERGES = 48894  # how many merge rules CLIP uses from the file
WORDS = regex.compile(r"'s|'t|'re|'ve|'m|'ll|'d|\p{L}+|\p{N}|[^\s\p{L}\p{N}]+", regex.IGNORECASE)
STOP = {
    "a",
    "an",
    "the",
    "of",
    "on",
    "in",
    "at",
    "by",
    "with",
    "and",
    "or",
    "to",
    "near",
    "beside",
    "is",
    "are",
    "my",
    "some",
}


def byte_symbols():
    """One printable character for each of the 256 possible bytes."""
    printable = [*range(33, 127), *range(161, 173), *range(174, 256)]
    others = [byte for byte in range(256) if byte not in printable]
    symbols = {byte: chr(byte) for byte in printable}
    return symbols | {byte: chr(256 + i) for i, byte in enumerate(others)}


class CaptionReader:
    def __init__(self, models):
        self.models = models  # the folder with the models
        packed = files("pypensieve").joinpath("clip_vocabulary.txt.gz").read_bytes()
        lines = gzip.decompress(packed).decode("utf-8").split("\n")
        merges = [tuple(line.split()) for line in lines[1 : MERGES + 1]]
        self.rank = {pair: i for i, pair in enumerate(merges)}
        self.symbols = byte_symbols()
        letters = list(self.symbols.values())
        pieces = letters + [x + "</w>" for x in letters] + ["".join(pair) for pair in merges]
        self.number = {piece: i for i, piece in enumerate(pieces)}
        self.start, self.end = len(pieces), len(pieces) + 1
        self.tag_number = {name: i for i, name in enumerate(load_tags()[0])}

    @cached_property
    def model(self):
        ort.disable_telemetry_events()  # Pensieve sends nothing anywhere
        return ort.InferenceSession(
            self.models / "clip_text.onnx", providers=["CPUExecutionProvider"]
        )

    @cached_property
    def tag_vectors(self):
        """What each tag means, as a CLIP vector."""
        with files("pypensieve").joinpath("tag_vectors.npz").open("rb") as file:
            return np.load(file)["vectors"].astype(np.float32)

    def split(self, word):
        """Join neighbouring letters, best-ranked pair first, until no rule fits."""
        parts = [*word[:-1], word[-1] + "</w>"]
        while len(parts) > 1:
            pairs = zip(parts, parts[1:], strict=False)
            best = min(pairs, key=lambda pair: self.rank.get(pair, MERGES))
            if best not in self.rank:
                break
            joined, i = [], 0
            while i < len(parts):
                if tuple(parts[i : i + 2]) == best:
                    joined.append(parts[i] + parts[i + 1])
                    i += 2
                else:
                    joined.append(parts[i])
                    i += 1
            parts = joined
        return parts

    def tokenize(self, text):
        text = html.unescape(html.unescape(ftfy.fix_text(text)))
        numbers = [self.start]
        for word in WORDS.findall(" ".join(text.split()).lower()):
            word = "".join(self.symbols[byte] for byte in word.encode("utf-8"))
            numbers += [self.number[piece] for piece in self.split(word)]
        numbers = numbers[: LENGTH - 1] + [self.end]
        tokens = np.zeros((1, LENGTH), np.int32)
        tokens[0, : len(numbers)] = numbers
        return tokens

    def vector(self, text):
        return self.model.run(None, {"tokens": self.tokenize(text)})[0][0]

    def find_tags(self, caption):
        """The tags a caption talks about. An unknown word becomes the tag closest in meaning."""
        words = re.findall(r"[a-z]+", caption.lower())
        found, i = [], 0
        while i < len(words):
            if words[i] in STOP:
                i += 1
                continue
            for size in (3, 2, 1):  # "palm tree" is better than "palm" and "tree"
                phrase = " ".join(words[i : i + size])
                if phrase in self.tag_number:
                    break
            if phrase in self.tag_number:
                found.append(self.tag_number[phrase])
            else:
                found.append(int((self.tag_vectors @ self.vector(phrase)).argmax()))
            i += size
        return found
