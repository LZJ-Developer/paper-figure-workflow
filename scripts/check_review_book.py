"""Check an additive PyMuPDF review book before replacing its previous edition."""

import argparse
from collections import Counter
from pathlib import Path

import pymupdf as pdf


def read_book(path, *, selections_only=False):
    with pdf.open(path) as doc:
        if len(doc) < 2:
            raise ValueError("Expected proof pages followed by a composition")

        def panels(page):
            # show_pdf_page creates one wrapper per placement around the shared form.
            objects = page.get_xobjects()
            wrappers = {ref for ref, _, parent, _ in objects if parent == 0}
            return [
                ref
                for ref, name, parent, _ in objects
                if name == "fullpage" and parent in wrappers
            ]

        proofs = []
        states = {}
        for index in range(len(doc) - 1):
            page = doc[index]
            forms = [] if selections_only else panels(page)
            boxes = [
                w
                for w in page.widgets()
                if w.field_type == pdf.PDF_WIDGET_TYPE_CHECKBOX
            ]
            if not boxes or (not selections_only and len(forms) != len(boxes)):
                raise ValueError(f"Page {index + 1} needs one checkbox per proof")
            for box in boxes:
                key = box.field_name
                if not key or key in states:
                    raise ValueError(
                        f"Missing or duplicate ID on page {index + 1}: {key}"
                    )
                states[key] = box.field_value not in (None, False, "Off", "")
            proofs.extend(forms)

        if selections_only:
            return states
        if len(set(proofs)) != len(proofs):
            raise ValueError("Repeated proof object")
        if Counter(proofs) != Counter(panels(doc[-1])):
            raise ValueError("Composition must reuse each proof object exactly once")
        return states


def check(current, previous=None, retired=()):
    states = read_book(current)
    old = read_book(previous, selections_only=True) if previous else {}
    removed = set(old) - set(states)
    changed = {key for key in old.keys() & states.keys() if old[key] != states[key]}
    if removed != set(retired) or changed:
        raise ValueError(
            f"Removed IDs {sorted(removed)}, changed selections {sorted(changed)}"
        )
    return len(states)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("current", type=Path)
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--retired", action="append", default=[], metavar="ID")
    args = parser.parse_args()
    try:
        print(f"{check(args.current, args.previous, args.retired)} proofs verified")
    except (OSError, ValueError, RuntimeError) as error:
        parser.error(str(error))
