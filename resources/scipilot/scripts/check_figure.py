"""Export checks. Strict mode blocks FAIL and UNKNOWN, not just crashes.

PASS covers implemented checks only, not scientific or visual approval.
"""
from __future__ import annotations
import argparse
import glob
import math
import os
import re
import sys
import xml.etree.ElementTree as ET

SEVERITY = {"INFO": 0, "WARN": 1, "UNKNOWN": 2, "FAIL": 3}
VECTOR_FORMATS = {"pdf", "svg", "eps"}
RASTER_OK_FORMATS = {"png", "tiff", "tif"}
JPEG_FORMATS = {"jpg", "jpeg"}


def _check_raster(path, ext, min_dpi, target_inches):
    issues, info = [], {"category": "raster", "ext": ext}
    if ext in JPEG_FORMATS:
        issues.append(("WARN", "JPEG is lossy; avoid it for text and line art."))
    try:
        from PIL import Image
    except ImportError:
        return [("UNKNOWN", "Pillow unavailable; raster checks did not run.")], info
    try:
        with Image.open(path) as im:
            info["size_px"] = im.size
            dpi = im.info.get("dpi")
            info["dpi"] = dpi
            im.load()
        with Image.open(path) as im:
            im.verify()
    except Exception as exc:
        return [("FAIL", f"Invalid raster file: {exc}")], info
    measured = None
    if dpi is not None:
        measured = tuple(float(v) for v in (dpi[:2] if isinstance(dpi, (tuple, list)) else (dpi, dpi)))
        if len(measured) != 2 or not all(math.isfinite(v) and v > 0 for v in measured):
            issues.append(("FAIL", "Invalid DPI metadata."))
            measured = None
        elif min(round(v) for v in measured) < min_dpi:
            issues.append(("FAIL", f"DPI x/y = {measured}; required >= {min_dpi} on both axes."))
    if target_inches:
        tw, th = target_inches
        effective = (info["size_px"][0] / tw, info["size_px"][1] / th)
        info["effective_dpi_at_target"] = effective
        if min(round(v) for v in effective) < min_dpi:
            issues.append(("FAIL", f"Effective DPI at target size = {effective}; required >= {min_dpi}."))
        if measured:
            physical = tuple(p / d for p, d in zip(info["size_px"], measured))
            info["size_inches"] = physical
            if any(abs(a-b) > 0.02 for a, b in zip(physical, target_inches)):
                issues.append(("WARN", f"Metadata size {physical} differs from target {target_inches}."))
    elif measured is None:
        issues.append(("UNKNOWN", "DPI unavailable; supply intended print width and height."))
    info["checks"] = ["raster_decode", "pixel_dimensions", "x_y_dpi"]
    return issues, info


def _check_pdf_fonts(path):
    try:
        from pypdf import PdfReader
    except ImportError:
        return [("UNKNOWN", "pypdf unavailable; PDF font checks did not run.")]
    issues, visited, checked = [], set(), set()

    def resolve(obj):
        return obj.get_object() if hasattr(obj, "get_object") else obj

    def inspect_font(obj):
        font = resolve(obj)
        key = (getattr(obj, "idnum", None), getattr(obj, "generation", None)) if hasattr(obj, "idnum") else id(font)
        if key in checked:
            return
        checked.add(key)
        name, subtype = str(font.get("/BaseFont", "unnamed")), str(font.get("/Subtype", ""))
        if subtype == "/Type3":
            issues.append(("FAIL", f"Type 3 font: {name}. Re-export with embedded TrueType for the editable workflow."))
            return
        descendants = font.get("/DescendantFonts")
        if descendants:
            for child in resolve(descendants):
                inspect_font(child)
            return
        desc = resolve(font.get("/FontDescriptor"))
        embedded = [resolve(desc.get(k)) for k in ("/FontFile", "/FontFile2", "/FontFile3") if desc and k in desc]
        if not embedded or not any(hasattr(stream, "get_data") and stream.get_data() for stream in embedded):
            issues.append(("FAIL", f"Font not embedded: {name} ({subtype})."))

    def walk(obj):
        resources = resolve(obj)
        if not resources:
            return
        key = (getattr(obj, "idnum", None), getattr(obj, "generation", None)) if hasattr(obj, "idnum") else id(resources)
        if key in visited:
            return
        visited.add(key)
        fonts = resolve(resources.get("/Font"))
        for font in (fonts or {}).values():
            inspect_font(font)
        for category in ("/XObject", "/Pattern"):
            objects = resolve(resources.get(category))
            for obj in (objects or {}).values():
                nested = resolve(obj)
                if nested.get("/Resources"):
                    walk(nested.get("/Resources"))

    try:
        reader = PdfReader(path, strict=True)
        if reader.is_encrypted and not reader.decrypt(""):
            return [("UNKNOWN", "Encrypted PDF could not be inspected.")]
        if not reader.pages:
            return [("FAIL", "PDF has no pages.")]
        for page in reader.pages:
            walk(page.get("/Resources"))
    except Exception as exc:
        issues.append(("UNKNOWN", f"PDF font traversal incomplete: {exc}"))
    return issues


def _check_pdf(path, min_dpi, target_inches):
    issues = _check_pdf_fonts(path)
    info = {"category": "pdf_container", "checks": ["pdf_fonts"]}
    try:
        import fitz
    except ImportError:
        return issues + [("UNKNOWN", "PyMuPDF unavailable; PDF decode, size and image-DPI checks did not run.")], info
    try:
        with fitz.open(path) as doc:
            if not doc.is_pdf or doc.page_count == 0:
                return issues + [("FAIL", "Not a nonempty PDF document.")], info
            if doc.needs_pass:
                return issues + [("UNKNOWN", "PDF password required.")], info
            if doc.is_repaired:
                issues.append(("UNKNOWN", "PDF needed parser repair; re-export before release."))
            info.update(pages=len(doc), page_inches=[], images=[])
            for index, page in enumerate(doc):
                size = (page.rect.width / 72, page.rect.height / 72)
                info["page_inches"].append(size)
                if target_inches and any(abs(a-b) > 0.01 for a, b in zip(size, target_inches)):
                    issues.append(("FAIL", f"Page {index+1}: physical size {size} != target {target_inches}."))
                page.get_pixmap(matrix=fitz.Matrix(0.2, 0.2))
                for image in page.get_image_info():
                    a, b, c, d, _, _ = image["transform"]
                    w, h = math.hypot(a, b), math.hypot(c, d)
                    if w <= 0 or h <= 0:
                        issues.append(("UNKNOWN", "PDF image has a degenerate display transform."))
                        continue
                    dpi = (image["width"] * 72 / w, image["height"] * 72 / h)
                    info["images"].append({"page": index+1, "pixels": [image["width"], image["height"]], "effective_dpi": dpi})
                    if min(round(x) for x in dpi) < min_dpi:
                        issues.append(("FAIL", f"Page {index+1}: embedded image effective DPI {dpi} < {min_dpi}."))
            info["checks"] += ["pdf_decode", "page_dimensions", "embedded_image_dpi"]
    except Exception as exc:
        issues.append(("FAIL", f"Invalid or unrenderable PDF: {exc}"))
    return issues, info


def _check_svg(path):
    issues = []
    try:
        with open(path, encoding="utf-8") as handle:
            data = handle.read()
        # Matplotlib emits a standard SVG public DOCTYPE without an entity subset.
        if "<!ENTITY" in data.upper() or re.search(r"<!DOCTYPE\s+[^>]*\[", data, re.IGNORECASE):
            return [("UNKNOWN", "SVG custom entities are not supported by this checker.")]
        root = ET.fromstring(data)
        if root.tag.split("}")[-1] != "svg":
            return [("FAIL", "XML root is not svg.")]
        for element in root.iter():
            tag = element.tag.split("}")[-1]
            if tag == "image":
                issues.append(("UNKNOWN", "SVG contains a raster/external image; verify effective resolution separately."))
            if tag in {"script", "foreignObject"}:
                issues.append(("FAIL", f"Active/foreign SVG content: {tag}."))
    except Exception as exc:
        issues.append(("FAIL", f"Invalid SVG: {exc}"))
    return issues


def check_figure(path, min_dpi=300, target_inches=None):
    path = os.fspath(path)
    info = {"path": path}
    if not math.isfinite(min_dpi) or min_dpi <= 0:
        raise ValueError("min_dpi must be positive")
    if target_inches and (len(target_inches) != 2 or not all(math.isfinite(v) and v > 0 for v in target_inches)):
        raise ValueError("target_inches must contain two positive finite values")
    if not os.path.isfile(path):
        return [("FAIL", f"File not found: {path}")], info
    ext = os.path.splitext(path)[1].lower().lstrip(".")
    info.update(ext=ext, size_bytes=os.path.getsize(path))
    if not info["size_bytes"]:
        return [("FAIL", "Empty file.")], info
    if ext in RASTER_OK_FORMATS | JPEG_FORMATS:
        issues, extra = _check_raster(path, ext, min_dpi, target_inches)
        info.update(extra)
    elif ext == "pdf":
        issues, extra = _check_pdf(path, min_dpi, target_inches)
        info.update(extra)
    elif ext == "svg":
        issues = _check_svg(path)
        info.update(category="svg_container", checks=["svg_xml", "embedded_content"])
    elif ext == "eps":
        with open(path, "rb") as handle:
            header = handle.read(4096)
        issues = ([("FAIL", "Invalid EPS header.")] if not header.startswith(b"%!PS-Adobe") or b"EPSF" not in header
                  else [("UNKNOWN", "EPS only header-checked; render and inspect with an EPS-capable tool.")])
    else:
        issues = [("UNKNOWN", f"Unsupported extension: {ext}")]
    return issues, info


def print_report(path, issues, info):
    print(f"\n--- {path} ---")
    print(f"  checks: {info.get('checks', [])}")
    if not issues:
        print("  [PASS] Implemented checks passed; scientific and visual review still required.")
        return "PASS"
    verdict = max(issues, key=lambda item: SEVERITY[item[0]])[0]
    for severity, message in sorted(issues, key=lambda item: -SEVERITY[item[0]]):
        print(f"  [{severity}] {message}")
    print(f"  >>> verdict: {verdict}")
    return verdict


def _cli():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("paths", nargs="+")
    p.add_argument("--min-dpi", type=int, default=300)
    p.add_argument("--width-in", type=float)
    p.add_argument("--height-in", type=float)
    p.add_argument("--strict", action="store_true", help="Exit 2 on FAIL or UNKNOWN; WARN is not an approval.")
    args = p.parse_args()
    if (args.width_in is None) != (args.height_in is None):
        p.error("provide both --width-in and --height-in")
    target = (args.width_in, args.height_in) if args.width_in is not None else None
    blocked = False
    try:
        for pattern in args.paths:
            for path in glob.glob(pattern) or [pattern]:
                issues, info = check_figure(path, args.min_dpi, target)
                verdict = print_report(path, issues, info)
                blocked |= verdict in {"FAIL", "UNKNOWN"}
    except ValueError as exc:
        p.error(str(exc))
    return 2 if args.strict and blocked else 0


if __name__ == "__main__":
    sys.exit(_cli())
