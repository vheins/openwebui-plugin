"""
title: Slideshow Generator
author: vheins
description: Generate interactive HTML slideshow with navigation (prev/next/keyboard) and auto-generated PDF download. Call this when user asks to create a slideshow, presentation, slide deck, ppt, or presentasi.
requirements: weasyprint
version: 1.2.0
"""

from __future__ import annotations

import json
import logging
import uuid
from io import BytesIO
from typing import Optional
from urllib.parse import quote

log = logging.getLogger(__name__)


THEME = {
    "bg": "#0f172a",
    "bg2": "#1e293b",
    "card": "rgba(255,255,255,0.06)",
    "accent1": "#3b82f6",
    "accent2": "#8b5cf6",
    "gradient": "linear-gradient(135deg, #3b82f6, #8b5cf6)",
    "text": "#f1f5f9",
    "muted": "#94a3b8",
    "border": "rgba(255,255,255,0.1)",
}


def _e(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#39;")
    )


def _wrap_interactive(html_content: str, title: str) -> str:
    t = THEME
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{_e(title)}</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  background: {t['bg']}; color: {t['text']};
  overflow: hidden; height: 100vh; width: 100vw; min-height: 600px;
}}
#slideshow {{
  position: relative; width: 100vw; height: calc(100vh - 56px); min-height: 544px;
  overflow: hidden;
}}
.slide-page {{
  position: absolute; top:0; left:0; width:100%; height:100%;
  display: flex; align-items: center; justify-content: center;
  opacity: 0; visibility: hidden; transition: opacity 0.4s ease;
  padding: 40px 40px 60px; overflow-y: auto;
}}
.slide-page.active {{ opacity: 1; visibility: visible; z-index: 10; }}
.slide-content {{
  max-width: 960px; width: 100%;
  background: {t['card']}; backdrop-filter: blur(20px);
  border: 1px solid {t['border']}; border-radius: 24px;
  padding: 40px 48px;
}}
.nav-bar {{
  position: fixed; bottom: 0; left: 0; right: 0; height: 52px;
  display: flex; align-items: center; justify-content: center; gap: 12px;
  z-index: 999; background: {t['bg2']};
  border-top: 1px solid {t['border']};
}}
.nav-btn {{
  width: 36px; height: 36px; border-radius: 10px; border: none;
  background: {t['card']}; color: {t['text']};
  font-size: 1.1rem; cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  transition: background 0.2s;
}}
.nav-btn:hover:not(:disabled) {{ background: {t['accent1']}; }}
.nav-btn:disabled {{ opacity: 0.3; cursor: default; }}
.counter {{
  font-size: 0.85rem; color: {t['muted']};
  min-width: 80px; text-align: center;
  font-variant-numeric: tabular-nums;
}}
.progress {{
  position: fixed; top: 0; left: 0; height: 3px; z-index: 999;
  background: {t['gradient']}; transition: width 0.4s ease;
}}
.slide-page img {{ max-width: 100%; border-radius: 12px; }}
.slide-page table {{ width: 100%; border-collapse: collapse; }}
.slide-page th, .slide-page td {{
  padding: 10px 14px; border: 1px solid {t['border']}; text-align: left;
}}
.slide-page th {{ background: {t['card']}; font-weight: 600; }}
.slide-page code {{ background: {t['card']}; padding: 2px 6px; border-radius: 4px; font-size: 0.9em; }}
.slide-page pre {{ background: {t['bg2']}; padding: 16px; border-radius: 12px; overflow-x: auto; }}
.slide-page h1 {{ font-size: 2.5rem; margin-bottom: 0.5em; }}
.slide-page h2 {{ font-size: 1.75rem; margin-bottom: 0.5em; }}
.slide-page h3 {{ font-size: 1.3rem; margin-bottom: 0.5em; }}
.slide-page p {{ line-height: 1.7; margin-bottom: 1em; }}
.slide-page ul, .slide-page ol {{ padding-left: 1.5em; line-height: 2; }}
::-webkit-scrollbar {{ width: 6px; }}
::-webkit-scrollbar-thumb {{ background: {t['border']}; border-radius: 3px; }}
@media (max-width: 768px) {{
  .slide-page {{ padding: 20px 16px 60px; }}
  .slide-content {{ padding: 20px; }}
}}
</style>
</head>
<body>
<div class="progress" id="progress" style="width:10%"></div>
<div id="slideshow">{html_content}</div>
<div class="nav-bar">
  <button class="nav-btn" id="prevBtn">◀</button>
  <span class="counter" id="counter">1 / <span id="total">0</span></span>
  <button class="nav-btn" id="nextBtn">▶</button>
</div>
<script>
(function() {{
  var cur = 0, pages = document.querySelectorAll('#slideshow > *');
  if (!pages.length) return;
  pages.forEach(function(p) {{ p.classList.add('slide-page'); var w = document.createElement('div'); w.className = 'slide-content'; while (p.firstChild) w.appendChild(p.firstChild); p.appendChild(w); }});
  pages = document.querySelectorAll('#slideshow > *');
  var total = pages.length;
  document.getElementById('total').textContent = total;

  function show(i) {{
    cur = i;
    for (var j = 0; j < total; j++) pages[j].classList.toggle('active', j === i);
    document.getElementById('counter').innerHTML = (i+1) + ' / ' + total;
    document.getElementById('prevBtn').disabled = i === 0;
    document.getElementById('nextBtn').disabled = i === total - 1;
    document.getElementById('progress').style.width = ((i+1)/total*100) + '%';
  }}
  show(0);

  document.getElementById('prevBtn').onclick = function() {{ if (cur > 0) show(cur - 1); }};
  document.getElementById('nextBtn').onclick = function() {{ if (cur < total - 1) show(cur + 1); }};

  document.addEventListener('keydown', function(e) {{
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown' || e.key === ' ') {{
      e.preventDefault(); if (cur < total - 1) show(cur + 1);
    }} else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') {{
      e.preventDefault(); if (cur > 0) show(cur - 1);
    }}
  }});

  window.parent.postMessage({{ type: 'iframe:height', height: 600 }}, '*');
}})();
</script>
</body>
</html>"""


def _wrap_pdf(html_content: str, title: str) -> str:
    t = THEME
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title>{_e(title)}</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
@page {{ size: A4 landscape; margin: 0; }}
body {{
  font-family: 'DejaVu Sans', 'DejaVu Sans Mono', sans-serif;
  background: {t['bg']}; color: {t['text']}; margin: 0;
}}
section, div[id] {{
  page-break-after: always;
  padding: 25mm 30mm;
  min-height: 210mm;
  box-sizing: border-box;
}}
h1 {{ font-size: 28pt; margin-bottom: 0.4em; }}
h2 {{ font-size: 22pt; margin-bottom: 0.4em; }}
h3 {{ font-size: 18pt; margin-bottom: 0.3em; }}
p {{ line-height: 1.6; margin-bottom: 0.8em; font-size: 12pt; }}
ul, ol {{ padding-left: 1.2em; line-height: 1.8; font-size: 12pt; }}
li {{ margin-bottom: 0.2em; }}
table {{ width: 100%; border-collapse: collapse; font-size: 11pt; }}
th, td {{ padding: 8px 12px; border: 1px solid {t['border']}; text-align: left; }}
th {{ font-weight: 600; }}
code {{ padding: 2px 5px; border-radius: 3px; font-size: 0.9em; }}
pre {{ padding: 12px; border-radius: 8px; overflow-x: auto; font-size: 10pt; }}
img {{ max-width: 100%; }}
</style>
</head>
<body>{html_content}</body>
</html>"""


def _generate_pdf(html: str) -> BytesIO:
    import weasyprint
    buf = BytesIO()
    weasyprint.HTML(string=html).write_pdf(buf)
    buf.seek(0)
    return buf


class Tools:
    class Valves:
        pass

    class UserValves:
        pass

    def __init__(self):
        pass

    async def generate_slideshow(
        self,
        html_content: str = "",
        title: str = "Presentation",
        __user__: Optional[dict] = None,
        __event_emitter__=None,
        __request__=None,
    ):
        """
        Generate interactive HTML slideshow with navigation and auto PDF download. Call this AFTER finishing your thinking and creating slide HTML.

        IMPORTANT — PDF font limitations: Do NOT use icon libraries (Font Awesome, Material Icons, Lucide, etc.) or emoji — they render as blank boxes in PDF. Also avoid Unicode symbols (→ ⇒ ► ★ ⚠️ ✅ ◆ ▸). Use ONLY plain ASCII text and markdown formatting. Example safe: <b>bold</b>, <i>italic</i>, <code>code</code>, <pre>block</pre>. Avoid complex flexbox/grid — use simple block layout.

        First create your slide HTML with one child element per slide, then pass it here.
        Example HTML: <section><h1>Title</h1><p>First slide content</p></section><section><h2>Slide 2</h2><ul><li>Point A</li><li>Point B</li></ul></section>

        :param html_content: Slide HTML content. Each direct child element becomes one slide. Use <section> or <div> tags.
        :param title: Presentation title (used for PDF filename and HTML title tag).
        :return: JSON status.
        """
        try:
            if not html_content or not html_content.strip():
                return json.dumps({"error": "html_content tidak boleh kosong"})

            embed_html = _wrap_interactive(html_content, title)

            if __event_emitter__:
                await __event_emitter__({
                    "type": "embeds",
                    "data": {"embeds": [embed_html]},
                })

            try:
                pdf_html = _wrap_pdf(html_content, title)
                pdf_buf = _generate_pdf(pdf_html)
                pdf_bytes = pdf_buf.getvalue()

                if pdf_bytes and __user__ and __request__:
                    from open_webui.storage.provider import Storage
                    from open_webui.models.files import Files, FileForm

                    filename = f"{title}.pdf"
                    pdf_buf.seek(0)
                    contents, file_path = Storage.upload_file(
                        pdf_buf, filename, {"type": "pdf"}
                    )

                    file_id = uuid.uuid4().hex
                    await Files.insert_new_file(
                        __user__["id"],
                        FileForm(
                            id=file_id,
                            filename=filename,
                            path=file_path,
                            data={"title": title},
                            meta={
                                "name": filename,
                                "content_type": "application/pdf",
                                "size": len(contents),
                            },
                        ),
                    )

                    base_url = str(__request__.base_url).rstrip("/")
                    dl_url = f"{base_url}/api/v1/files/{file_id}/content/{quote(filename)}"

                    await __event_emitter__({
                        "type": "chat:message:files",
                        "data": {
                            "files": [
                                {
                                    "id": file_id,
                                    "type": "file",
                                    "url": dl_url,
                                    "name": filename,
                                    "size": len(contents),
                                    "content_type": "application/pdf",
                                }
                            ]
                        },
                    })

                    await __event_emitter__({
                        "type": "message",
                        "data": {
                            "content": f"\n📥 **Download PDF:** [{filename}]({dl_url})"
                        },
                    })

                    msg = f"Slideshow '{title}' siap"
                else:
                    msg = "Slideshow siap"
            except ImportError:
                log.warning("xhtml2pdf not installed")
                msg = "Slideshow ready (PDF unavailable, weasyprint library not installed)"
            except Exception as e:
                log.exception(f"PDF generation error: {e}")
                msg = f"Slideshow siap (PDF gagal: {str(e)})"

            return json.dumps({
                "status": "success",
                "message": msg,
            }, ensure_ascii=False)

        except Exception as e:
            log.exception(f"generate_slideshow error: {e}")
            return json.dumps({"error": f"Error: {str(e)}"})
