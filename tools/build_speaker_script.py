"""Render reports/NorthStar_speaker_script.md to HTML and PDF (headless Edge), in the project's report style.

    .venv\\Scripts\\python.exe tools\\build_speaker_script.py
"""
import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


br = _load("build_report", "build_report.py")
cr = _load("build_complete_report", "build_complete_report.py")
SRC = ROOT / "reports" / "NorthStar_speaker_script.md"
CSS = br.CSS + """
section.chapter { page-break-before: auto; } h3 { font-size: 12.5pt; margin-top: 14pt; border-bottom: 1px solid #d8d6cf; padding-bottom: 2pt; }
blockquote { border-left: 4px solid #2a78d6; background: #f7faff; margin: 6pt 0; padding: 4pt 10pt; page-break-inside: avoid; break-inside: avoid; }
h3 { page-break-after: avoid; } table.handoff td { border-left: 4px solid #2a78d6; border-bottom: none; background: #f7faff; padding: 6pt 10pt; font-size: 9.4pt; }
.md p { margin: 0 0 5pt; } .md ul { margin: 2pt 0 6pt; }
"""


def render(md_text):
    head, body = md_text.split("\n", 1)
    title = head.lstrip("# ").strip()
    lines, out = body.splitlines(), []
    quote = []
    for ln in lines:  # blockquotes (handoff lines) are kept together
        if ln.startswith(">"):
            quote.append(ln.lstrip("> ").rstrip())
            continue
        if quote:
            out.append("@@QUOTE@@" + "\x1f".join(q for q in quote if q))
            quote = []
        out.append(ln)
    if quote:
        out.append("@@QUOTE@@" + "\x1f".join(q for q in quote if q))
    html_parts, buf = [], []
    for ln in out:
        if ln.startswith("@@QUOTE@@"):
            html_parts.append(cr.md("\n".join(buf)))
            buf = []
            strip = lambda h: h.replace('<div class="md">', "").replace("</div>", "").replace("<p>", "").replace("</p>", "")
            inner = "<br><br>".join(strip(cr.md(q)) for q in ln[9:].split("\x1f"))
            html_parts.append(f'<table class="handoff"><tr><td>{inner}</td></tr></table>')  # a table row never splits across pages
        else:
            buf.append(ln)
    html_parts.append(cr.md("\n".join(buf)))
    body = "\n".join(html_parts).replace("<h3>Handoff", '<h3 style="page-break-before: always; break-before: page">Handoff')  # handoff starts a page
    return title, body


def main():
    title, body = render(SRC.read_text(encoding="utf-8"))
    page = f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{title}</title><style>{CSS}</style></head><body><h1>{title}</h1>{body}</body></html>'
    html_path, pdf_path = SRC.with_suffix(".html"), SRC.with_suffix(".pdf")
    html_path.write_text(page, encoding="utf-8")
    profile = Path.home() / "AppData" / "Local" / "Temp" / "northstar_edge_profile"
    subprocess.run([str(br.EDGE), "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files", f"--user-data-dir={profile}",
                    f"--print-to-pdf={pdf_path}", html_path.resolve().as_uri()], capture_output=True, text=True, timeout=240)
    if not pdf_path.exists():
        sys.exit("PDF not written")
    pages = pdf_path.read_bytes().count(b"/Type /Page") - pdf_path.read_bytes().count(b"/Type /Pages")
    print(f"Wrote {pdf_path} (about {pages} pages)")


if __name__ == "__main__":
    main()
