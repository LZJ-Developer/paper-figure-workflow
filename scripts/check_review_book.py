"""Check an additive PyMuPDF review book before replacing its previous edition."""

import argparse
from collections import Counter
from pathlib import Path

import pymupdf as pdf


def read_book(
    path, *, selections_only=False, columns=2, compositions=1, require_original=False
):
    if require_original and columns != 3:
        raise ValueError("Original image check requires --columns 3")
    if columns not in (2, 3) or compositions < 1:
        raise ValueError("Expected two or three columns and at least one composition")
    with pdf.open(path) as doc:
        if len(doc) <= compositions:
            raise ValueError("Expected proof pages followed by a composition")

        def panels(page):
            # show_pdf_page creates one wrapper per placement around the shared form.
            objects = page.get_xobjects()
            wrappers = {
                ref: pdf.Rect(rect) * page.transformation_matrix
                for ref, _, parent, rect in objects
                if parent == 0
            }
            return [
                (ref, wrappers[parent])
                for ref, name, parent, _ in objects
                if name == "fullpage" and parent in wrappers
            ]

        proofs = []
        replicas = set()
        states = {}
        for index in range(len(doc) - compositions):
            page = doc[index]
            forms = [] if selections_only else panels(page)
            boxes = [
                w
                for w in page.widgets()
                if w.field_type == pdf.PDF_WIDGET_TYPE_CHECKBOX
            ]
            if not boxes or (
                not selections_only and len(forms) != (columns - 1) * len(boxes)
            ):
                raise ValueError(f"Page {index + 1} needs one checkbox per proof")
            for box in boxes:
                key = box.field_name
                if not key or key in states:
                    raise ValueError(
                        f"Missing or duplicate ID on page {index + 1}: {key}"
                    )
                states[key] = box.field_value not in (None, False, "Off", "")
            if selections_only:
                continue
            if columns == 2:
                proofs.extend(ref for ref, _ in forms)
                continue
            # Paint order may differ from visual order. Each row starts at its
            # checkbox and ends just above the next one.
            originals = []
            if require_original:
                # Exclude images inside a replica or an adaptation. Use the
                # unrotated page coordinates returned by get_image_info().
                bounds = page.rect * page.derotation_matrix
                originals = [
                    pdf.Rect(info["bbox"]) & bounds for info in page.get_image_info()
                ]
            starts = sorted(box.rect.y0 for box in boxes) + [page.rect.height]
            for index_in_page, top in enumerate(starts[:-1]):
                bottom = starts[index_in_page + 1]
                row = sorted(
                    ((ref, r) for ref, r in forms if top <= (r.y0 + r.y1) / 2 < bottom),
                    key=lambda entry: entry[1].x0,
                )
                if len(row) != 2 or row[0][1].x1 > row[1][1].x0 + 0.5:
                    raise ValueError(
                        f"Page {index + 1} needs a replica and adaptation per row"
                    )
                if require_original:
                    middle = row[0][1]
                    if not any(
                        not image.is_empty
                        and image.x1 <= middle.x0 + 0.5
                        and top <= (image.y0 + image.y1) / 2 < bottom
                        for image in originals
                    ):
                        raise ValueError(
                            f"Page {index + 1} row {index_in_page + 1} "
                            "needs a left-column original image"
                        )
                replicas.add(row[0][0])
                proofs.append(row[1][0])

        if selections_only:
            return states
        if len(set(proofs)) != len(proofs):
            raise ValueError("Repeated proof object")
        if replicas.intersection(proofs):
            raise ValueError("Replica reused as adaptation")
        placed = []
        for index in range(len(doc) - compositions, len(doc)):
            objects = panels(doc[index])
            if not objects:
                raise ValueError(f"Empty composition on page {index + 1}")
            placed.extend(ref for ref, _ in objects)
        if Counter(proofs) != Counter(placed):
            raise ValueError("Composition must reuse each proof object exactly once")
        return states


def check(
    current,
    previous=None,
    retired=(),
    *,
    columns=2,
    compositions=1,
    previous_compositions=None,
    require_original=False,
):
    states = read_book(
        current,
        columns=columns,
        compositions=compositions,
        require_original=require_original,
    )
    old_count = compositions if previous_compositions is None else previous_compositions
    old = (
        read_book(previous, selections_only=True, compositions=old_count)
        if previous
        else {}
    )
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
    parser.add_argument(
        "--require-original",
        action="store_true",
        help="With --columns 3, require an embedded image left of each replica.",
    )
    parser.add_argument("--retired", action="append", default=[], metavar="ID")
    parser.add_argument(
        "--columns",
        type=int,
        choices=(2, 3),
        default=2,
        help="Proof columns. Use 3 for original, replica and adaptation.",
    )
    parser.add_argument(
        "--compositions", type=int, default=1, help="Number of trailing assembly pages"
    )
    parser.add_argument(
        "--previous-compositions",
        type=int,
        help="Override assembly count for the old book",
    )
    args = parser.parse_args()
    try:
        count = check(
            args.current,
            args.previous,
            args.retired,
            columns=args.columns,
            require_original=args.require_original,
            compositions=args.compositions,
            previous_compositions=args.previous_compositions,
        )
        print(f"{count} proofs verified")
    except (OSError, ValueError, RuntimeError) as error:
        parser.error(str(error))
