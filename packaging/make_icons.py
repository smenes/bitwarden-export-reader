"""Regenerate icon.png and icon.ico from icon.svg.

Run after changing the SVG:  python packaging/make_icons.py
The .ico holds several sizes (PNG-compressed entries, supported since Windows Vista).
"""

import struct
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

ASSETS = Path(__file__).resolve().parent.parent / "src" / "bwreader" / "assets"
ICO_SIZES = [16, 24, 32, 48, 64, 128, 256]


def render(renderer: QSvgRenderer, size: int) -> bytes:
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter)
    painter.end()
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(data)


def main() -> None:
    QGuiApplication([])
    renderer = QSvgRenderer(str(ASSETS / "icon.svg"))

    (ASSETS / "icon.png").write_bytes(render(renderer, 256))

    images = [render(renderer, size) for size in ICO_SIZES]
    header = struct.pack("<HHH", 0, 1, len(images))  # reserved, type = icon, count
    offset = len(header) + 16 * len(images)
    directory = b""
    for size, png in zip(ICO_SIZES, images, strict=True):
        side = 0 if size >= 256 else size  # 0 means 256 in the ICO format
        directory += struct.pack("<BBBBHHII", side, side, 0, 0, 1, 32, len(png), offset)
        offset += len(png)
    (ASSETS / "icon.ico").write_bytes(header + directory + b"".join(images))
    print("icon.png and icon.ico written in", ASSETS)


if __name__ == "__main__":
    main()
