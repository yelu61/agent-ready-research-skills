"""Offline checks for omics-figure-craft from an isolated package copy."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib


SOURCE = Path(__file__).resolve().parents[1] / "skills/omics-figure-craft"


def _make_png(width: int, height: int, dpi: float | None) -> bytes:
    def chunk(ctype: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + b"\xff\xff\xff" * width for _ in range(height))
    parts = [b"\x89PNG\r\n\x1a\n", chunk(b"IHDR", ihdr)]
    if dpi is not None:
        ppm = round(dpi / 0.0254)
        parts.append(chunk(b"pHYs", struct.pack(">IIB", ppm, ppm, 1)))
    parts.append(chunk(b"IDAT", zlib.compress(raw)))
    parts.append(chunk(b"IEND", b""))
    return b"".join(parts)


def _make_tiff(width: int, height: int, dpi: int) -> bytes:
    # Minimal little-endian TIFF with 5 sorted IFD entries (width, height, XRes, YRes, ResUnit).
    header = b"II" + struct.pack("<HI", 42, 8)
    n_entries = 5
    ifd_size = 2 + n_entries * 12 + 4
    xres_off = 8 + ifd_size
    yres_off = xres_off + 8
    entries = b"".join(
        [
            struct.pack("<HHII", 256, 4, 1, width),
            struct.pack("<HHII", 257, 4, 1, height),
            struct.pack("<HHII", 282, 5, 1, xres_off),
            struct.pack("<HHII", 283, 5, 1, yres_off),
            struct.pack("<HHII", 296, 3, 1, 2),  # inches
        ]
    )
    ifd = struct.pack("<H", n_entries) + entries + struct.pack("<I", 0)
    rationals = struct.pack("<II", dpi, 1) + struct.pack("<II", dpi, 1)
    return header + ifd + rationals


def _make_pdf(width_mm: float, height_mm: float) -> bytes:
    w_pt = width_mm * 72.0 / 25.4
    h_pt = height_mm * 72.0 / 25.4
    return (
        b"%PDF-1.4\n"
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
        + f"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 {w_pt:.2f} {h_pt:.2f}] >> endobj\n".encode("ascii")
        + b"%%EOF\n"
    )


class OmicsFigureCraftTests(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.dir = Path(td.name)
        shutil.copytree(SOURCE, self.dir / "package")
        self.cli = self.dir / "package/scripts/verify_figure_exports.py"

    def call(self, *args):
        return subprocess.run(
            [sys.executable, str(self.cli), *map(str, args)],
            cwd=self.dir,
            capture_output=True,
            text=True,
        )

    def test_isolated_help(self):
        res = self.call("--help")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("--width-mm", res.stdout)
        self.assertIn("--min-tiff-dpi", res.stdout)

    def test_valid_svg_passes_json(self):
        svg = self.dir / "valid.svg"
        svg.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 518.74 666.14">'
            '<g id="panel_a">'
            '<text style="font-size: 8px; font-family: Arial;">a</text>'
            '<text font-size="6.5pt">n = 120</text>'
            "</g></svg>",
            encoding="utf-8",
        )
        res = self.call(
            "--svg",
            svg,
            "--width-mm",
            "183",
            "--height-mm",
            "235",
            "--require-label",
            "a",
            "--require-label",
            "n = 120",
            "--json",
            "--strict",
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        payload = json.loads(res.stdout)
        self.assertEqual(payload["status"], "PASS")
        self.assertEqual(payload["fail_count"], 0)

    def test_svg_detects_font_floor_image_size_and_label_issues(self):
        svg = self.dir / "bad.svg"
        svg.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 500">'
            '<text style="font-size: 4.0pt;">tiny</text>'
            '<image href="data:image/png;base64,AAAA" width="10" height="10"/>'
            "</svg>",
            encoding="utf-8",
        )
        res = self.call(
            "--svg",
            svg,
            "--width-mm",
            "183",
            "--height-mm",
            "235",
            "--require-label",
            "missing_label",
            "--json",
        )
        self.assertEqual(res.returncode, 1)
        payload = json.loads(res.stdout)
        failed_checks = {f["check"] for f in payload["findings"] if f["level"] == "FAIL"}
        self.assertTrue({"width", "height", "font_size", "embedded_image", "required_labels"}.issubset(failed_checks))

    def test_png_dpi_pass_and_fail(self):
        ok_png = self.dir / "ok.png"
        low_png = self.dir / "low.png"
        ok_png.write_bytes(_make_png(20, 20, 300))
        low_png.write_bytes(_make_png(20, 20, 72))
        self.assertEqual(self.call("--png", ok_png, "--min-png-dpi", "300").returncode, 0)
        res = self.call("--png", low_png, "--min-png-dpi", "300", "--json")
        self.assertEqual(res.returncode, 1)
        self.assertEqual(json.loads(res.stdout)["fail_count"], 1)

    def test_pdf_dimensions_pass_and_fail(self):
        ok_pdf = self.dir / "ok.pdf"
        bad_pdf = self.dir / "bad.pdf"
        ok_pdf.write_bytes(_make_pdf(183.0, 235.0))
        bad_pdf.write_bytes(_make_pdf(150.0, 200.0))
        ok = self.call("--pdf", ok_pdf, "--width-mm", "183", "--height-mm", "235", "--json")
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        bad = self.call("--pdf", bad_pdf, "--width-mm", "183", "--height-mm", "235", "--json")
        self.assertEqual(bad.returncode, 1)
        failed_checks = {f["check"] for f in json.loads(bad.stdout)["findings"] if f["level"] == "FAIL"}
        self.assertIn("width", failed_checks)
        self.assertIn("height", failed_checks)

    def test_tiff_dpi_pass_and_fail(self):
        ok_tif = self.dir / "ok.tiff"
        low_tif = self.dir / "low.tiff"
        ok_tif.write_bytes(_make_tiff(100, 120, 600))
        low_tif.write_bytes(_make_tiff(100, 120, 150))
        ok = self.call("--tiff", ok_tif, "--min-tiff-dpi", "600", "--json")
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        self.assertEqual(json.loads(ok.stdout)["status"], "PASS")
        bad = self.call("--tiff", low_tif, "--min-tiff-dpi", "600", "--json")
        self.assertEqual(bad.returncode, 1)
        self.assertEqual(json.loads(bad.stdout)["fail_count"], 1)


if __name__ == "__main__":
    unittest.main()
