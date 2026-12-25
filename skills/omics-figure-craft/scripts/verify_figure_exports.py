#!/usr/bin/env python3
"""Post-export structural verifier for publication PDF, SVG, PNG, and TIFF figures.

Standard-library only. Uses Poppler (`pdfinfo`, `pdffonts`) and libtiff
(`tiffinfo`) automatically when installed for deeper checks, and reports
graceful WARN findings when optional external tools are absent.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from pathlib import Path


PT_PER_MM = 72.0 / 25.4
MM_PER_PT = 25.4 / 72.0
MM_PER_PX_96 = 25.4 / 96.0
MM_PER_IN = 25.4


@dataclass
class Finding:
    level: str  # PASS | WARN | FAIL
    artifact: str
    check: str
    message: str


def _parse_length_to_mm(raw: str | None) -> float | None:
    if not raw:
        return None
    m = re.fullmatch(r"\s*([0-9]+(?:\.[0-9]+)?)\s*(mm|cm|in|pt|px|)\s*", raw)
    if not m:
        return None
    val, unit = float(m.group(1)), m.group(2)
    if unit == "mm":
        return val
    if unit == "cm":
        return val * 10.0
    if unit == "in":
        return val * MM_PER_IN
    if unit in ("pt", ""):
        return val * MM_PER_PT
    if unit == "px":
        return val * MM_PER_PX_96
    return None


def _extract_svg_dims_mm(root: ET.Element) -> tuple[float | None, float | None, str]:
    vb = root.attrib.get("viewBox")
    w_attr = root.attrib.get("width")
    h_attr = root.attrib.get("height")
    w_mm = _parse_length_to_mm(w_attr)
    h_mm = _parse_length_to_mm(h_attr)
    if w_mm is not None and h_mm is not None:
        return w_mm, h_mm, "width/height"
    if vb:
        parts = re.split(r"[\s,]+", vb.strip())
        if len(parts) == 4:
            try:
                vw, vh = float(parts[2]), float(parts[3])
                return vw * MM_PER_PT, vh * MM_PER_PT, "viewBox(pt)"
            except ValueError:
                pass
    return None, None, "unknown"


def _parse_font_size_pt(elem: ET.Element) -> float | None:
    raw = elem.attrib.get("font-size")
    style = elem.attrib.get("style", "")
    if not raw and style:
        m = re.search(r"font-size\s*:\s*([^;]+)", style)
        if m:
            raw = m.group(1).strip()
    if not raw:
        return None
    m = re.fullmatch(r"\s*([0-9]+(?:\.[0-9]+)?)\s*(pt|px|)\s*", raw)
    if not m:
        return None
    val, unit = float(m.group(1)), m.group(2)
    if unit in ("pt", "px", ""):
        # In matplotlib and R svglite pt-scaled viewBoxes, numeric px/pt values
        # represent final print pt directly.
        return val
    return None


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def check_svg(
    path: Path,
    width_mm: float | None,
    height_mm: float | None,
    tol_mm: float,
    min_font_pt: float,
    max_font_pt: float,
    require_labels: list[str],
    allow_svg_image: bool,
) -> list[Finding]:
    name = path.name
    findings: list[Finding] = []
    if not path.is_file():
        return [Finding("FAIL", name, "exists", f"SVG file not found: {path}")]
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        return [Finding("FAIL", name, "xml", f"Invalid SVG XML: {exc}")]

    if _local_name(root.tag) != "svg":
        findings.append(Finding("FAIL", name, "root", f"Unexpected root tag: {root.tag}"))

    w_mm, h_mm, src = _extract_svg_dims_mm(root)
    if w_mm is None or h_mm is None:
        findings.append(Finding("WARN", name, "size", "Could not determine SVG dimensions."))
    else:
        if width_mm is not None and abs(w_mm - width_mm) > tol_mm:
            findings.append(
                Finding("FAIL", name, "width", f"SVG width {w_mm:.2f} mm != target {width_mm:.2f} mm (tol {tol_mm}, via {src}).")
            )
        if height_mm is not None and abs(h_mm - height_mm) > tol_mm:
            findings.append(
                Finding("FAIL", name, "height", f"SVG height {h_mm:.2f} mm != target {height_mm:.2f} mm (tol {tol_mm}, via {src}).")
            )
        if (width_mm is None or abs(w_mm - width_mm) <= tol_mm) and (
            height_mm is None or abs(h_mm - height_mm) <= tol_mm
        ):
            findings.append(Finding("PASS", name, "size", f"SVG dimensions {w_mm:.2f} x {h_mm:.2f} mm ({src})."))

    texts: list[str] = []
    font_sizes: list[float] = []
    image_count = 0
    for elem in root.iter():
        lname = _local_name(elem.tag)
        if lname == "text":
            full_text = "".join(elem.itertext()).strip()
            if full_text:
                texts.append(full_text)
            fs = _parse_font_size_pt(elem)
            if fs is None:
                for child in elem.iter():
                    cfs = _parse_font_size_pt(child)
                    if cfs is not None:
                        fs = cfs
                        break
            if fs is not None:
                font_sizes.append(fs)
        elif lname == "image":
            image_count += 1

    if not texts:
        findings.append(
            Finding("FAIL", name, "editable_text", "SVG has 0 <text> elements (text may be outlined or missing).")
        )
    else:
        findings.append(Finding("PASS", name, "editable_text", f"SVG contains {len(texts)} editable <text> elements."))

    if font_sizes:
        fmin, fmax = min(font_sizes), max(font_sizes)
        if fmin < min_font_pt or fmax > max_font_pt:
            findings.append(
                Finding(
                    "FAIL",
                    name,
                    "font_size",
                    f"SVG font sizes {fmin:.2f}–{fmax:.2f} pt outside allowed range [{min_font_pt}, {max_font_pt}] pt.",
                )
            )
        else:
            findings.append(Finding("PASS", name, "font_size", f"SVG font sizes {fmin:.2f}–{fmax:.2f} pt."))
    elif texts:
        findings.append(Finding("WARN", name, "font_size", "No explicit font-size values parsed from SVG <text> nodes."))

    if image_count > 0:
        level = "PASS" if allow_svg_image else "FAIL"
        msg = (
            f"SVG contains {image_count} embedded <image> element(s) (allowed)."
            if allow_svg_image
            else f"SVG contains {image_count} unexpected embedded <image> element(s)."
        )
        findings.append(Finding(level, name, "embedded_image", msg))
    else:
        findings.append(Finding("PASS", name, "embedded_image", "No embedded raster <image> in SVG."))

    if require_labels:
        joined = "\n".join(texts)
        missing = [lbl for lbl in require_labels if lbl not in texts and lbl not in joined]
        if missing:
            findings.append(Finding("FAIL", name, "required_labels", f"Missing required label(s): {missing}"))
        else:
            findings.append(Finding("PASS", name, "required_labels", f"All {len(require_labels)} required label(s) present."))

    return findings


def _check_pdf_fallback(path: Path) -> tuple[int | None, float | None, float | None]:
    data = path.read_bytes()
    pages = len(re.findall(rb"/Type\s*/Page(?![sA-Za-z])", data)) or None
    mb = re.search(
        rb"/MediaBox\s*\[\s*([\-0-9.]+)\s+([\-0-9.]+)\s+([\-0-9.]+)\s+([\-0-9.]+)\s*\]",
        data,
    )
    if mb:
        x0, y0, x1, y1 = (float(mb.group(i)) for i in range(1, 5))
        return pages, abs(x1 - x0) * MM_PER_PT, abs(y1 - y0) * MM_PER_PT
    return pages, None, None


def check_pdf(
    path: Path,
    width_mm: float | None,
    height_mm: float | None,
    tol_mm: float,
) -> list[Finding]:
    name = path.name
    findings: list[Finding] = []
    if not path.is_file():
        return [Finding("FAIL", name, "exists", f"PDF file not found: {path}")]
    with path.open("rb") as fh:
        header = fh.read(8)
    if not header.startswith(b"%PDF-"):
        return [Finding("FAIL", name, "magic", "File does not begin with a valid %PDF- header.")]

    pages: int | None = None
    w_mm: float | None = None
    h_mm: float | None = None
    if shutil.which("pdfinfo"):
        proc = subprocess.run(["pdfinfo", str(path)], capture_output=True, text=True)
        if proc.returncode == 0:
            mp = re.search(r"^Pages:\s*(\d+)", proc.stdout, re.MULTILINE)
            if mp:
                pages = int(mp.group(1))
            ms = re.search(r"^Page size:\s*([0-9.]+)\s*x\s*([0-9.]+)\s*pts", proc.stdout, re.MULTILINE)
            if ms:
                w_mm = float(ms.group(1)) * MM_PER_PT
                h_mm = float(ms.group(2)) * MM_PER_PT
    if pages is None or w_mm is None or h_mm is None:
        fp, fw, fh = _check_pdf_fallback(path)
        pages = pages if pages is not None else fp
        w_mm = w_mm if w_mm is not None else fw
        h_mm = h_mm if h_mm is not None else fh

    if pages is None:
        findings.append(Finding("WARN", name, "pages", "Could not determine PDF page count."))
    elif pages != 1:
        findings.append(Finding("FAIL", name, "pages", f"Expected single-page PDF, found {pages} pages."))
    else:
        findings.append(Finding("PASS", name, "pages", "Single-page PDF."))

    if w_mm is None or h_mm is None:
        findings.append(Finding("WARN", name, "size", "Could not determine PDF page size."))
    else:
        ok = True
        if width_mm is not None and abs(w_mm - width_mm) > tol_mm:
            findings.append(
                Finding("FAIL", name, "width", f"PDF width {w_mm:.2f} mm != target {width_mm:.2f} mm (tol {tol_mm}).")
            )
            ok = False
        if height_mm is not None and abs(h_mm - height_mm) > tol_mm:
            findings.append(
                Finding("FAIL", name, "height", f"PDF height {h_mm:.2f} mm != target {height_mm:.2f} mm (tol {tol_mm}).")
            )
            ok = False
        if ok:
            findings.append(Finding("PASS", name, "size", f"PDF page size {w_mm:.2f} x {h_mm:.2f} mm."))

    if shutil.which("pdffonts"):
        proc = subprocess.run(["pdffonts", str(path)], capture_output=True, text=True)
        if proc.returncode != 0:
            findings.append(Finding("WARN", name, "fonts", f"pdffonts failed: {proc.stderr.strip()}"))
        else:
            lines = [ln for ln in proc.stdout.splitlines() if ln.strip()][2:]
            if not lines:
                findings.append(Finding("WARN", name, "fonts", "No embedded font entries reported by pdffonts."))
            else:
                type3 = [ln for ln in lines if "Type 3" in ln]
                unembedded = [
                    ln for ln in lines if not re.search(r"\b(?:yes|no)\s+yes\s+yes\b|\byes\s+yes\s+(?:yes|no)\b", ln)
                ]
                # Explicitly check the 'emb' column via whitespace split from the end.
                emb_missing = []
                for ln in lines:
                    tokens = ln.split()
                    if len(tokens) >= 6 and tokens[-6] != "yes" and tokens[-5] != "yes":
                        emb_missing.append(ln)
                if type3:
                    findings.append(Finding("FAIL", name, "type3_fonts", f"Found {len(type3)} Type 3 font(s)."))
                else:
                    findings.append(Finding("PASS", name, "type3_fonts", "No Type 3 fonts detected."))
                if emb_missing:
                    findings.append(Finding("FAIL", name, "embedded_fonts", f"{len(emb_missing)} font(s) appear unembedded."))
                elif unembedded and len(lines) == 0:
                    findings.append(Finding("WARN", name, "embedded_fonts", "Could not confirm embedded font flags."))
                else:
                    findings.append(Finding("PASS", name, "embedded_fonts", f"Checked {len(lines)} font table row(s)."))
    else:
        findings.append(
            Finding("WARN", name, "fonts", "pdffonts not found on PATH; embedded/Type 3 font audit skipped.")
        )

    return findings


def check_png(path: Path, min_dpi: float) -> list[Finding]:
    name = path.name
    findings: list[Finding] = []
    if not path.is_file():
        return [Finding("FAIL", name, "exists", f"PNG file not found: {path}")]
    data = path.read_bytes()
    if len(data) < 33 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return [Finding("FAIL", name, "magic", "Invalid PNG signature.")]

    width = height = 0
    dpi_x: float | None = None
    dpi_y: float | None = None
    pos = 8
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        chunk = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR" and len(chunk) >= 8:
            width, height = struct.unpack(">II", chunk[:8])
        elif ctype == b"pHYs" and len(chunk) == 9:
            ppu_x, ppu_y, unit = struct.unpack(">IIB", chunk)
            if unit == 1:  # pixels per meter
                dpi_x = ppu_x * 0.0254
                dpi_y = ppu_y * 0.0254
        elif ctype == b"IEND":
            break

    if width <= 0 or height <= 0:
        return [Finding("FAIL", name, "pixels", "Invalid PNG dimensions in IHDR.")]
    findings.append(Finding("PASS", name, "pixels", f"PNG pixels {width} x {height}."))

    if dpi_x is None or dpi_y is None:
        findings.append(Finding("WARN", name, "dpi", "PNG lacks pHYs DPI metadata."))
    elif min(dpi_x, dpi_y) + 0.5 < min_dpi:
        findings.append(
            Finding("FAIL", name, "dpi", f"PNG DPI {dpi_x:.1f} x {dpi_y:.1f} below minimum {min_dpi:.1f}.")
        )
    else:
        findings.append(Finding("PASS", name, "dpi", f"PNG DPI {dpi_x:.1f} x {dpi_y:.1f}."))
    return findings


def _parse_tiff_metadata(path: Path) -> tuple[int | None, int | None, float | None, float | None]:
    data = path.read_bytes()
    if len(data) < 8:
        return None, None, None, None
    endian = "<" if data[:2] == b"II" else (">" if data[:2] == b"MM" else None)
    if endian is None:
        return None, None, None, None
    magic = struct.unpack(endian + "H", data[2:4])[0]
    if magic != 42:
        return None, None, None, None
    ifd_offset = struct.unpack(endian + "I", data[4:8])[0]
    if ifd_offset + 2 > len(data):
        return None, None, None, None
    count = struct.unpack(endian + "H", data[ifd_offset : ifd_offset + 2])[0]
    tags: dict[int, int | float] = {}
    for idx in range(count):
        base = ifd_offset + 2 + idx * 12
        if base + 12 > len(data):
            break
        tag, ftype, fcount = struct.unpack(endian + "HHI", data[base : base + 8])
        raw_val = data[base + 8 : base + 12]
        if ftype == 3 and fcount == 1:  # SHORT
            tags[tag] = struct.unpack(endian + "H", raw_val[:2])[0]
        elif ftype == 4 and fcount == 1:  # LONG
            tags[tag] = struct.unpack(endian + "I", raw_val)[0]
        elif ftype == 5 and fcount == 1:  # RATIONAL
            roff = struct.unpack(endian + "I", raw_val)[0]
            if roff + 8 <= len(data):
                num, den = struct.unpack(endian + "II", data[roff : roff + 8])
                if den:
                    tags[tag] = num / den
    width = int(tags[256]) if 256 in tags else None
    height = int(tags[257]) if 257 in tags else None
    unit = tags.get(296, 2)  # TIFF default is inches (2)
    rx = float(tags[282]) if 282 in tags else None
    ry = float(tags[283]) if 283 in tags else None
    if unit == 3:  # centimeters -> inches
        rx = rx * 2.54 if rx is not None else None
        ry = ry * 2.54 if ry is not None else None
    return width, height, rx, ry


def check_tiff(path: Path, min_dpi: float) -> list[Finding]:
    name = path.name
    findings: list[Finding] = []
    if not path.is_file():
        return [Finding("FAIL", name, "exists", f"TIFF file not found: {path}")]
    width, height, dpi_x, dpi_y = _parse_tiff_metadata(path)
    if (width is None or height is None or dpi_x is None or dpi_y is None) and shutil.which("tiffinfo"):
        proc = subprocess.run(["tiffinfo", str(path)], capture_output=True, text=True)
        if proc.returncode == 0:
            mw = re.search(r"Image Width:\s*(\d+)\s+Image Length:\s*(\d+)", proc.stdout)
            if mw:
                width, height = int(mw.group(1)), int(mw.group(2))
            mr = re.search(r"Resolution:\s*([0-9.]+),\s*([0-9.]+)", proc.stdout)
            if mr:
                dpi_x, dpi_y = float(mr.group(1)), float(mr.group(2))
                if "pixels/cm" in proc.stdout:
                    dpi_x *= 2.54
                    dpi_y *= 2.54

    if width is None or height is None or width <= 0 or height <= 0:
        return [Finding("FAIL", name, "pixels", "Invalid or unreadable TIFF dimensions.")]
    findings.append(Finding("PASS", name, "pixels", f"TIFF pixels {width} x {height}."))

    if dpi_x is None or dpi_y is None:
        findings.append(Finding("WARN", name, "dpi", "TIFF lacks resolution metadata."))
    elif min(dpi_x, dpi_y) + 0.5 < min_dpi:
        findings.append(
            Finding("FAIL", name, "dpi", f"TIFF DPI {dpi_x:.1f} x {dpi_y:.1f} below minimum {min_dpi:.1f}.")
        )
    else:
        findings.append(Finding("PASS", name, "dpi", f"TIFF DPI {dpi_x:.1f} x {dpi_y:.1f}."))
    return findings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--svg", type=Path, help="Path to exported SVG file.")
    parser.add_argument("--pdf", type=Path, help="Path to exported PDF file.")
    parser.add_argument("--png", type=Path, help="Path to exported PNG preview.")
    parser.add_argument("--tiff", type=Path, help="Path to exported print TIFF.")
    parser.add_argument("--width-mm", type=float, help="Expected figure width in mm.")
    parser.add_argument("--height-mm", type=float, help="Expected figure height in mm.")
    parser.add_argument("--tol-mm", type=float, default=0.2, help="Allowed size tolerance in mm (default: 0.2).")
    parser.add_argument("--min-font-pt", type=float, default=5.5, help="Minimum allowed SVG font size in pt (default: 5.5).")
    parser.add_argument("--max-font-pt", type=float, default=12.0, help="Maximum allowed SVG font size in pt (default: 12.0).")
    parser.add_argument(
        "--require-label",
        action="append",
        default=[],
        help="Text substring required inside SVG <text> nodes (repeatable).",
    )
    parser.add_argument("--min-png-dpi", type=float, default=300.0, help="Minimum PNG DPI (default: 300).")
    parser.add_argument("--min-tiff-dpi", type=float, default=600.0, help="Minimum TIFF DPI (default: 600).")
    parser.add_argument("--allow-svg-image", action="store_true", help="Allow embedded <image> nodes in SVG.")
    parser.add_argument("--json", action="store_true", help="Emit JSON report.")
    parser.add_argument("--strict", action="store_true", help="Treat WARN findings as non-zero exit.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not any((args.svg, args.pdf, args.png, args.tiff)):
        parser.error("Provide at least one artifact (--svg, --pdf, --png, or --tiff).")

    findings: list[Finding] = []
    if args.svg:
        findings.extend(
            check_svg(
                args.svg,
                args.width_mm,
                args.height_mm,
                args.tol_mm,
                args.min_font_pt,
                args.max_font_pt,
                args.require_label,
                args.allow_svg_image,
            )
        )
    if args.pdf:
        findings.extend(check_pdf(args.pdf, args.width_mm, args.height_mm, args.tol_mm))
    if args.png:
        findings.extend(check_png(args.png, args.min_png_dpi))
    if args.tiff:
        findings.extend(check_tiff(args.tiff, args.min_tiff_dpi))

    n_fail = sum(1 for f in findings if f.level == "FAIL")
    n_warn = sum(1 for f in findings if f.level == "WARN")
    status = "FAIL" if n_fail else ("WARN" if n_warn else "PASS")

    if args.json:
        payload = {
            "status": status,
            "fail_count": n_fail,
            "warn_count": n_warn,
            "findings": [asdict(f) for f in findings],
        }
        print(json.dumps(payload, indent=2))
    else:
        for f in findings:
            print(f"[{f.level}] {f.artifact} :: {f.check} — {f.message}")
        print(f"Summary: {status} ({len(findings)} checks, {n_warn} warn, {n_fail} fail)")

    if n_fail or (args.strict and n_warn):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
