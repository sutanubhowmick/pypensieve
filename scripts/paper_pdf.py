"""Make the white paper's PDF from the same text as its web page.

    python scripts/paper_pdf.py

It needs the docs tools (pip install -e ".[docs]") and Google Chrome or Chromium, which prints
the page.  Nothing is sent anywhere.
"""

from __future__ import annotations

import base64
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "docs" / "paper" / "index.md"
PDF = PAGE.with_name("pensieve-white-paper.pdf")
MAC = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

EXTENSIONS = ["admonition", "fenced_code", "tables", "toc", "smarty"]

STYLE = """
@page { size: Letter; margin: 20mm 20mm 19mm;
        @bottom-left { content: "Pensieve white paper"; font: 8pt Helvetica, sans-serif;
                       color: #667; }
        @bottom-right { content: counter(page); font: 8pt Helvetica, sans-serif; color: #667; } }
body { font: 10pt/1.5 "Helvetica Neue", Helvetica, Arial, sans-serif; color: #1b2733; margin: 0; }
h1 { font-size: 23pt; line-height: 1.2; color: #1f3a5f; margin: 0 0 5mm; }
h2 { font-size: 15pt; color: #1f3a5f; margin: 8mm 0 2.5mm; break-after: avoid; }
h3 { font-size: 11.5pt; color: #1f3a5f; margin: 5.5mm 0 1.8mm; break-after: avoid; }
h2#summary { margin-top: 5mm; }
p { margin: 0 0 2.8mm; orphans: 3; widows: 3; }
p:has(+ table), p:has(+ pre), p:has(+ ul), p:has(+ ol), p:has(+ .eq),
ol:has(+ .eq), ol:has(+ .eq) > li:last-child { break-after: avoid; }
a { color: #1f4e8c; text-decoration: none; }
figure { margin: 2mm 0 4.5mm; break-inside: avoid; }
figure img { width: 100%; display: block; }
figcaption { font-size: 8.8pt; line-height: 1.4; color: #44525f; margin-top: 1.5mm; }
.eq { font: 13pt/1.6 "STIX Two Text", "STIX Two Math", Georgia, "Times New Roman", serif;
      text-align: center; margin: 1mm 0 3.5mm; break-inside: avoid; }
.eq b { color: #c2570c; }
.eq math { font-family: "STIX Two Math", "STIX Two Text", math, serif; }
.eq math { font-size: 12.5pt; }
sub, sup { line-height: 0; }
code { font: 0.9em Menlo, "DejaVu Sans Mono", monospace; }
pre { background: #f3f6f9; border-left: 2.5pt solid #1f4e8c; padding: 2.5mm 3.5mm;
      margin: 1mm 0 4mm; white-space: pre-wrap; overflow-wrap: anywhere; line-height: 1.45;
      break-inside: avoid; }
pre code { font-size: 8.2pt; }
.authors { border-top: 1.5pt solid #b9770e; padding-top: 3mm; margin-bottom: 6mm;
           line-height: 1.55; }
.admonition { border: 0.6pt solid #b9770e; background: #fdf8ee; padding: 2.5mm 3.5mm 0.5mm;
              margin: 0 0.5mm 4mm; break-inside: avoid; }
.admonition-title { font-weight: bold; margin-bottom: 1mm; }
table { border-collapse: collapse; width: 100%; margin: 1.5mm 0 4.5mm; font-size: 9pt;
        line-height: 1.4; border-bottom: 0.8pt solid #1f3a5f; break-inside: avoid; }
th { text-align: left; background: #e8eef5; color: #1f3a5f; }
th, td { padding: 1.3mm 2.2mm; vertical-align: top; }
tr { break-inside: avoid; }
td { border-top: 0.3pt solid #c9d3dd; }
table code { white-space: nowrap; }
ol, ul { padding-left: 6mm; margin: 0 0 3mm; } li { margin-bottom: 1.2mm; }
h3#the-photos ~ ul { columns: 2; column-gap: 8mm; font-size: 8.2pt; line-height: 1.35; }
h3#the-photos ~ ul li { margin-bottom: 0.7mm; break-inside: avoid; }
"""


def drawing(match: re.Match) -> str:
    """The SVG itself in place of its file name: the PDF keeps it sharp and self-contained."""
    data = base64.b64encode(PAGE.with_name(match[1]).read_bytes()).decode()
    return f'src="data:image/svg+xml;base64,{data}"'


def body(text: str) -> tuple[str, str]:
    """(title, HTML) of the page, without its settings and the parts meant for the web only."""
    text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.DOTALL)
    text = re.sub(r"<!-- web only -->.*?<!-- end -->", "", text, flags=re.DOTALL)
    if links := re.findall(r"\]\((?!https?:|mailto:|#)[^)]+\)", text):
        sys.exit(f"These links work only on the website: {links}")
    title = re.search(r"^# (.+)$", text, flags=re.MULTILINE)[1]
    html = markdown.markdown(text, extensions=EXTENSIONS)
    return title, re.sub(r'src="([\w-]+\.svg)"', drawing, html)


def main() -> None:
    linux = shutil.which("google-chrome") or shutil.which("chromium")
    chrome = MAC if Path(MAC).exists() else linux
    if not chrome:
        sys.exit("Google Chrome or Chromium was not found.")
    title, html = body(PAGE.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as folder:
        page = Path(folder) / "paper.html"
        page.write_text(
            f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="author" content="Sutanu Bhowmick"><title>{title}</title>'
            f"<style>{STYLE}</style></head><body>{html}</body></html>",
            encoding="utf-8",
        )
        subprocess.run(
            [
                chrome,
                "--headless=new",
                f"--user-data-dir={folder}/profile",
                "--no-first-run",
                "--disable-background-networking",
                "--no-pdf-header-footer",
                f"--print-to-pdf={PDF}",
                page.as_uri(),
            ],
            check=True,
            capture_output=True,
            timeout=60,
        )
    print(f"{PDF.relative_to(ROOT)}: {PDF.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
