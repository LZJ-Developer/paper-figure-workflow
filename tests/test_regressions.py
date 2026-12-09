"""Regression tests for demonstrated data/export/checker failures; synthetic only."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout
import io

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image
import fitz

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "resources/scipilot/scripts"
sys.path.insert(0, str(SCRIPTS))
from profile_data import profile_data
from export_figure import export_figure
from check_figure import check_figure
import check_figure as checker
from layout_tools import add_panel_labels


class RegressionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)

    def tearDown(self):
        plt.close("all")
        self.tmp.cleanup()

    def cli(self, script, *args):
        return subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)],
                              capture_output=True, text=True, encoding="utf-8", timeout=60)

    def test_undefined_correlation_and_strict_json(self):
        frame = pd.DataFrame({"constant": [.5]*8, "variable": np.arange(8)*.1+.2})
        info = profile_data(frame)
        self.assertTrue(any("undefined" in str(w).lower() for w in info["warnings"]))
        path = self.out / "data.csv"
        frame.to_csv(path, index=False)
        result = self.cli("profile_data.py", path, "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        parsed = json.loads(result.stdout, parse_constant=lambda s: self.fail(f"Non-standard JSON {s}"))
        self.assertNotIn('"very strong"', json.dumps(parsed["correlation"]))
        # Healthy control: true positive association must remain finite.
        good = profile_data(pd.DataFrame({"a": np.arange(8)*.2, "b": np.arange(8)*.3}))
        self.assertNotIn("undefined", str(good["warnings"]).lower())

    def test_types(self):
        info = profile_data(pd.DataFrame({"empty_float": [np.nan]*8,
            "empty_object": pd.Series([None]*8, dtype=object),
            "labels": pd.Series(["A", "B"]*4, dtype="string")}))
        types = {k:v["type"] for k,v in info["columns"].items()}
        self.assertEqual(types["empty_float"], "unknown")
        self.assertEqual(types["empty_object"], "unknown")
        self.assertEqual(types["labels"], "categorical")

    def test_malformed_formats_and_unknown(self):
        for ext in ["pdf", "svg", "eps"]:
            path = self.out / f"bad.{ext}"
            path.write_text("not a figure", encoding="utf-8")
            self.assertEqual(self.cli("check_figure.py", path, "--strict").returncode, 2)
        eps = self.out / "header_only.eps"
        eps.write_text("%!PS-Adobe-3.0 EPSF-3.0\n", encoding="utf-8")
        self.assertEqual(self.cli("check_figure.py", eps, "--strict").returncode, 2)

    def test_raster_dpi_both_axes(self):
        for dpi, expected in [((300,300),0), ((300,72),2), ((72,300),2)]:
            path = self.out / f"{dpi[0]}_{dpi[1]}.png"
            Image.new("RGB", (600,600), "white").save(path, dpi=dpi)
            self.assertEqual(self.cli("check_figure.py", path, "--strict").returncode, expected)

    def test_missing_parsers_block_strict(self):
        fig, ax = plt.subplots()
        path = self.out / "valid.pdf"
        export_figure(fig,str(path.with_suffix("")),formats=["pdf"])
        for missing in ["pypdf", "fitz"]:
            with patch.dict(sys.modules,{missing:None}):
                issues, _ = check_figure(path)
                self.assertTrue(any(s=="UNKNOWN" for s,m in issues),issues)
                with patch.object(sys,"argv",["check_figure.py",str(path),"--strict"]), redirect_stdout(io.StringIO()):
                    self.assertEqual(checker._cli(),2)

    def test_nested_type3_and_cid_fonts(self):
        for fonttype in [3,42]:
            path = self.out / f"font{fonttype}.pdf"
            with plt.rc_context({"pdf.fonttype":fonttype, "font.family":"DejaVu Sans"}):
                fig, ax = plt.subplots()
                ax.set_title("Font check")
                fig.savefig(path)
            with fitz.open(path) as src, fitz.open() as dest:
                page = dest.new_page(width=src[0].rect.width, height=src[0].rect.height)
                page.show_pdf_page(page.rect, src, 0)
                nested = self.out / f"nested{fonttype}.pdf"
                dest.save(nested)
            for test_path in [path,nested]:
                issues, _ = check_figure(test_path)
                if fonttype == 3:
                    self.assertTrue(any(s == "FAIL" and "Type 3" in m for s,m in issues), issues)
                else:
                    self.assertEqual(issues, [])

    def test_lowres_image_in_pdf(self):
        path = self.out / "lowres.pdf"
        with fitz.open() as doc:
            page = doc.new_page(width=252,height=189)
            pix = fitz.Pixmap(fitz.csRGB,(0,0,10,10),False)
            pix.clear_with(100)
            page.insert_image(page.rect,pixmap=pix)
            doc.save(path)
        issues, info = check_figure(path)
        self.assertTrue(any(s=="FAIL" and "DPI" in m for s,m in issues), issues)
        self.assertLess(info["images"][0]["effective_dpi"][0],4)

    def test_size_dpi_and_gray_noninterference(self):
        fig, ax = plt.subplots(figsize=(3.5,2.625),dpi=100)
        ax.imshow(np.arange(100).reshape(10,10),interpolation="nearest")
        base = self.out / "main"
        export_figure(fig,str(base),formats=["png","pdf"],dpi=600,transparent=True)
        original = (self.out/"main.png").read_bytes()
        export_figure(fig,str(base),formats=["pdf"],dpi=600,transparent=True,grayscale_preview=True)
        self.assertEqual(original,(self.out/"main.png").read_bytes())
        with Image.open(self.out/"main.png") as a, Image.open(self.out/"main_grayscale.png") as b:
            self.assertEqual(a.size,b.size)
            self.assertEqual(a.getpixel((0,0))[-1],0)
            self.assertEqual(b.getpixel((0,0))[-1],0)
            self.assertGreater(min(b.info["dpi"]),599)
        with fitz.open(self.out/"main.pdf") as doc:
            self.assertAlmostEqual(doc[0].rect.width/72,3.5,places=5)
            self.assertAlmostEqual(doc[0].rect.height/72,2.625,places=5)
            im=doc[0].get_image_info()[0]
            self.assertGreater(im["width"]*72/(im["bbox"][2]-im["bbox"][0]),599)

    def test_colorbar_not_panel(self):
        fig, ax = plt.subplots()
        fig.colorbar(ax.imshow(np.arange(4).reshape(2,2)),ax=ax)
        labels=add_panel_labels(fig)
        self.assertEqual([t.get_text() for t in labels],["a"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
