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

    def book(
        self,
        name,
        ids=("A", "B"),
        layout=("B", "A"),
        selected="B",
        *,
        triple=False,
        split=False,
        same=False,
    ):
        path = self.root / name
        with pdf.open() as doc, pdf.open() as parts:
            for key in ids:
                parts.new_page().insert_text((20, 20), key)
            if triple:
                parts.new_page().insert_text((20, 20), "layout")
            proof = doc.new_page()
            for i, key in enumerate(ids):
                top = 120 * i
                proof.show_pdf_page(pdf.Rect(120, top, 200, top + 100), parts, i)
                if triple:
                    # Draw the middle column last and share a layout across rows.
                    proof.show_pdf_page(
                        pdf.Rect(10, top, 80, top + 100), parts, i if same else len(ids)
                    )
                box = pdf.Widget()
                box.field_name = key
                box.field_type = pdf.PDF_WIDGET_TYPE_CHECKBOX
                box.field_value = key == selected
                box.rect = pdf.Rect(90, top + 20, 110, top + 40)
                proof.add_widget(box)
            page = doc.new_page()
            for i, key in enumerate(layout):
                if split and i:
                    page = doc.new_page()
                page.show_pdf_page(
                    pdf.Rect(i * 100, 0, i * 100 + 90, 110),
                    parts,
                    len(ids) if key == "layout" else ids.index(key),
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

    def test_three_columns_migration_and_reorder(self):
        old = self.book("old.pdf")
        current = self.book("new.pdf", ids=("B", "A"), triple=True, split=True)
        self.assertEqual(
            check(current, old, columns=3, compositions=2, previous_compositions=1), 2
        )
        with self.assertRaisesRegex(ValueError, "changed selections"):
            check(self.book("lost.pdf", triple=True, selected=None), old, columns=3)

    def test_exclude_replica_from_composition(self):
        for layout in [("A", "layout"), ("A", "B", "layout"), ("B", "B")]:
            with self.assertRaisesRegex(ValueError, "Composition"):
                check(self.book("wrong.pdf", triple=True, layout=layout), columns=3)
        with self.assertRaisesRegex(ValueError, "Replica reused"):
            check(self.book("duplicate.pdf", triple=True, same=True), columns=3)

    def test_missing_replica(self):
        with self.assertRaisesRegex(ValueError, "checkbox"):
            check(self.book("missing.pdf"), columns=3)
