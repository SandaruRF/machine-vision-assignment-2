"""Export notebook.ipynb to 225516A_a02.pdf and check the eight-page limit.

Cells tagged "hide-input" show only their output in the PDF.

Run from this folder:  uv run --with nbconvert --with playwright --with pypdf export_pdf.py
Needs Brave or Chrome, and an internet connection for the MathJax equations.
"""
import shutil
import tempfile
from pathlib import Path

from nbconvert import HTMLExporter
from playwright.sync_api import sync_playwright
from pypdf import PdfReader
from traitlets.config import Config

NOTEBOOK, OUTPUT, PAGE_LIMIT = Path("notebook.ipynb"), Path("225516A_a02.pdf"), 8
CSS = """
@page { size: A4; margin: 15mm 17mm 16mm;
        @bottom-center { content: counter(page) " / " counter(pages); font: 8pt sans-serif; color: #666; } }
body { font: 10pt/1.5 "Noto Serif", Georgia, serif; color: #191919; margin: 0; }
h1 { font-size: 17pt; margin: 0 0 3pt; } h2 { font-size: 14pt; margin: 16pt 0 5pt; }
h3 { font-size: 11.5pt; margin: 11pt 0 4pt; } h2, h3 { break-after: avoid; }
p, ul { margin: 6pt 0; } ul { padding-left: 14pt; } li { margin: 1pt 0; }
a { color: #1a5fb4; } .anchor-link { display: none; }
pre { font: 7.4pt/1.35 "DejaVu Sans Mono", monospace; margin: 0; white-space: pre-wrap; }
code { font: 8.4pt "DejaVu Sans Mono", monospace; }
.jp-CodeCell .highlight, div.input .highlight { background: #f6f7f9; border-left: 2pt solid #c9ced6;
        padding: 5pt 8pt; margin: 7pt 0; break-inside: avoid; }
.jp-OutputArea-output pre, .output_text pre { color: #333; padding: 1pt 6pt; }
table { border-collapse: collapse; margin: 7pt auto; font-size: 8.4pt; break-inside: avoid; border: 0; }
th, td { white-space: nowrap; padding: 2.4pt 6pt; border: 0; border-bottom: 0.4pt solid #d5d8dd; text-align: right; }
thead th { border-bottom: 0.8pt solid #555; } tbody th, .text_cell_render td, .text_cell_render th, .jp-MarkdownCell td, .jp-MarkdownCell th { text-align: left; }
img { display: block; max-width: 100%; height: auto; margin: 7pt auto; break-inside: avoid; }
mjx-container[display="true"] { margin: 4pt 0 !important; }
"""
MATHJAX = """<script>MathJax = {tex: {inlineMath: [['$', '$']], displayMath: [['$$', '$$']]}};</script>
<script src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-svg.js"></script>"""

# Stop a line break between an equation and the punctuation after it.
KEEP_PUNCTUATION = """() => document.querySelectorAll('mjx-container:not([display])').forEach(math => {
    const text = math.nextSibling, mark = text?.nodeType === 3 && text.data.match(/^[.,;:)]+/);
    if (!mark) return;
    const span = document.createElement('span');
    span.style.whiteSpace = 'nowrap';
    math.replaceWith(span);
    span.append(math, mark[0]);
    text.data = text.data.slice(mark[0].length);
})"""

browser = next(filter(None, map(shutil.which, ("brave-browser", "google-chrome", "chromium"))), None)
if browser is None:
    raise SystemExit("Install Brave, Chrome or Chromium to print the PDF.")

settings = Config()
settings.TagRemovePreprocessor.enabled = True
settings.TagRemovePreprocessor.remove_input_tags = {"hide-input"}     # keep output, drop code
exporter = HTMLExporter(config=settings, template_name="basic",
                        exclude_input_prompt=True, exclude_output_prompt=True)
body, resources = exporter.from_filename(str(NOTEBOOK))
pygments = "\n".join(resources["inlining"]["css"][:1])
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{OUTPUT.stem}</title>
<style>{pygments}</style><style>{CSS}</style>{MATHJAX}</head><body>{body}</body></html>"""

with tempfile.TemporaryDirectory() as folder, sync_playwright() as playwright:
    html = Path(folder, "report.html")
    html.write_text(page, encoding="utf-8")
    window = playwright.chromium.launch(executable_path=browser)
    tab = window.new_page()
    tab.goto(html.as_uri(), wait_until="load")
    tab.evaluate("MathJax.startup.promise.then(() => true)")
    tab.evaluate(KEEP_PUNCTUATION)
    tab.pdf(path=str(OUTPUT), prefer_css_page_size=True, print_background=True)
    window.close()

pages = len(PdfReader(OUTPUT).pages)
print(f"{OUTPUT}: {pages} pages (limit {PAGE_LIMIT})")
if pages > PAGE_LIMIT:
    raise SystemExit("Over the page limit: each extra page costs 20 marks.")
