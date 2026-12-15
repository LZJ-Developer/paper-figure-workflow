import tempfile
import unittest
from pathlib import Path

try:
    import pymupdf as pdf
except ModuleNotFoundError:
    pdf = None
else:
    from scripts.check_review_book import check


@unittest.skipIf(pdf is None, "Optional PyMuPDF dependency")
class ReviewBookTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def book(self, name, ids=("A", "B"), layout=("B", "A"), selected="B"):
        path = self.root / name
        with pdf.open() as doc, pdf.open() as parts:
            for key in ids:
                parts.new_page().insert_text((20, 20), key)
            proof = doc.new_page()
            for i, key in enumerate(ids):
                top = 120 * i
                proof.show_pdf_page(pdf.Rect(120, top, 200, top + 100), parts, i)
                box = pdf.Widget()
                box.field_name = key
                box.field_type = pdf.PDF_WIDGET_TYPE_CHECKBOX
                box.field_value = key == selected
                box.rect = pdf.Rect(90, top + 20, 110, top + 40)
                proof.add_widget(box)
            page = doc.new_page()
            for i, key in enumerate(layout):
                page.show_pdf_page(
                    pdf.Rect(i * 100, 0, i * 100 + 90, 110), parts, ids.index(key)
                )
            doc.save(path)
        return path

    def test_order_and_selection(self):
        old = self.book("old.pdf")
        self.assertEqual(check(self.book("new.pdf", ids=("B", "A")), old), 2)
        with self.assertRaisesRegex(ValueError, "changed selections"):
            check(self.book("lost.pdf", selected=None), old)

    def test_missing_and_repeated(self):
        for order in [("A",), ("A", "A")]:
            with self.assertRaisesRegex(ValueError, "Composition"):
                check(self.book("wrong.pdf", layout=order))

    def test_retirement(self):
        old = self.book("old.pdf")
        current = self.book("new.pdf", ids=("B",), layout=("B",))
        with self.assertRaisesRegex(ValueError, "Removed IDs"):
            check(current, old)
        self.assertEqual(check(current, old, ["A"]), 1)
