"""Copy the phone control page out of firmware/Lik/page.h into app/index.html (the https / Bluetooth web app).

Run after editing page.h:   python tools/export_app.py
"""
import pathlib

root = pathlib.Path(__file__).resolve().parent.parent
src = (root / "firmware" / "Lik" / "page.h").read_text(encoding="utf-8")
html = src.split('R"rawliteral(', 1)[1].split(')rawliteral"', 1)[0]
out = root / "app" / "index.html"
out.parent.mkdir(exist_ok=True)
out.write_text(html, encoding="utf-8")
print(f"wrote {out} ({len(html)} bytes)")
