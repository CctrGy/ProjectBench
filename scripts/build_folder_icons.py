"""Build matching SVG/ICO assets. Development only: requires Pillow."""
import json
from pathlib import Path

from PIL import Image, ImageDraw

DEST = Path(__file__).resolve().parents[1] / "src/projectbench/web/folder-icons"
# Simple shared line geometry in a 64x64 view box: identical badges on web and Windows.
KINDS = {
    "project": ("Proyecto", "#62b6ff", [[(25, 30), (43, 30), (43, 47), (25, 47), (25, 30)], [(29, 35), (39, 35)], [(29, 40), (36, 40)]]),
    "docs": ("Documentación", "#d8b576", [[(25, 28), (39, 28), (44, 33), (44, 48), (25, 48), (25, 28)], [(30, 36), (39, 36)], [(30, 41), (39, 41)]]),
    "hardware": ("Hardware", "#65d6b1", [[(27, 30), (42, 30), (42, 45), (27, 45), (27, 30)], [(23, 34), (27, 34)], [(23, 41), (27, 41)], [(42, 34), (47, 34)], [(42, 41), (47, 41)], [(32, 26), (32, 30)], [(38, 45), (38, 49)]]),
    "tools": ("Utilidades", "#f3a978", [[(27, 29), (32, 34), (39, 34), (42, 29), (44, 35), (40, 40), (35, 40), (28, 48), (24, 44), (32, 37), (27, 34), (27, 29)]]),
    "data": ("Datos", "#b59bf4", [[(25, 31), (34, 28), (44, 31), (34, 35), (25, 31), (25, 45), (34, 49), (44, 45), (44, 31)], [(25, 38), (34, 42), (44, 38)]]),
    "api": ("API", "#87c6ff", [[(29, 31), (23, 38), (29, 45)], [(40, 31), (46, 38), (40, 45)], [(37, 29), (32, 47)]]),
    "cli": ("Comandos / CLI", "#88dcc5", [[(25, 32), (32, 38), (25, 44)], [(35, 44), (44, 44)]]),
    "protocols": ("Protocolos", "#e2a2ef", [[(24, 33), (44, 33), (40, 29)], [(44, 43), (24, 43), (28, 47)]]),
    "guides": ("Guías", "#e6ce81", [[(23, 30), (29, 28), (34, 31), (40, 28), (46, 30), (46, 47), (40, 45), (34, 48), (29, 45), (23, 47), (23, 30)], [(34, 31), (34, 48)]]),
    "media": ("Medios", "#ed99b1", [[(24, 29), (45, 29), (45, 47), (24, 47), (24, 29)], [(25, 43), (32, 36), (38, 42), (41, 38), (45, 43)]]),
}
PATHS = {".project": "project", ".docs": "docs", ".hardware": "hardware", ".tools": "tools", ".data": "data",
         **{f".docs/{k}": k for k in ("api", "cli", "protocols", "guides", "media")}}


def build():
    DEST.mkdir(parents=True, exist_ok=True)
    catalog = {"schema": 1, "paths": PATHS, "types": {}}
    folder = [(6, 14), (26, 14), (32, 21), (58, 21), (58, 53), (6, 53), (6, 14)]
    for key, (label, color, lines) in KINDS.items():
        points = lambda line: " ".join(f"{x},{y}" for x, y in line)
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><path d="M6 14H26L32 21H58V53H6Z" fill="{color}"/><path d="M6 24H58V53H6Z" fill="#182c38"/>'
        for line in lines:
            svg += f'<polyline points="{points(line)}" fill="none" stroke="{color}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>'
        (DEST / f"{key}.svg").write_text(svg + "</svg>\n", encoding="utf-8")
        scale = 4
        image = Image.new("RGBA", (256, 256))
        draw = ImageDraw.Draw(image)
        draw.polygon([(x * scale, y * scale) for x, y in folder], fill=color)
        draw.rectangle((24, 96, 232, 212), fill="#182c38")
        for line in lines:
            draw.line([(x * scale, y * scale) for x, y in line], fill=color, width=10, joint="curve")
        image.save(DEST / f"{key}.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
        catalog["types"][key] = {"label": label, "svg": f"{key}.svg", "ico": f"{key}.ico"}
    (DEST / "catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
