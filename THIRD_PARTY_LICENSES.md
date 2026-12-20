# Third-party licenses

Pensieve itself is licensed under Apache-2.0. It builds on the work below.

## Included in the package

| What | Source | License |
|---|---|---|
| Tag list, thresholds and tag embeddings | [Recognize Anything](https://github.com/xinyu1205/recognize-anything) | Apache-2.0 |
| CLIP vocabulary and text splitting rules | [CLIP](https://github.com/openai/CLIP) | MIT |

The notices are in [NOTICE](https://github.com/sutanubhowmick/pypensieve/blob/main/NOTICE).

## Models, downloaded on first use

| Model | Source | License |
|---|---|---|
| RAM++, converted to ONNX and stored in 8-bit | [Recognize Anything](https://github.com/xinyu1205/recognize-anything) | Apache-2.0 |
| CLIP ViT-B/16, converted to ONNX | [CLIP](https://github.com/openai/CLIP) | MIT |

The converted files, with their licenses and notices, are on
[Hugging Face](https://huggingface.co/sutanubhowmick/pypensieve-models).

## Libraries, installed next to Pensieve

These are not part of the Pensieve package. `pipx` or `pip` downloads them from PyPI.

| Library | License |
|---|---|
| ftfy | Apache-2.0 |
| NumPy | BSD-3-Clause and others |
| ONNX Runtime | MIT |
| Pillow | MIT-CMU |
| pillow-heif | BSD-3-Clause; its ready-made packages are GPLv2, see below |
| regex | Apache-2.0 and CNRI-Python |
| Requests | Apache-2.0 |
| Streamlit | Apache-2.0 |

They install further libraries of their own, under the licenses Apache-2.0, BSD, MIT, MPL-2.0
and PSF-2.0.

The ready-made packages of pillow-heif contain libheif and libde265 (LGPLv3) and x265 (GPLv2),
so its authors give these packages as a whole under GPLv2. This matters if you want to
redistribute Pensieve together with its libraries, for example in an installer.
