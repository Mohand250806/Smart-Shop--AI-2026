"""Safe, idempotent category correction utility for demonstrably misclassified products.

Usage (from backend/):
    python scripts/fix_product_categories.py            # dry-run (default, read-only)
    python scripts/fix_product_categories.py --apply    # update only demonstrably wrong categories

Rules:
- Never deletes any product or drops any table.
- Never modifies price, store, review, wishlist, alert, or user data.
- Corrects ONLY rows whose title unambiguously proves a different canonical category
  (e.g. a Refrigerator stored under "Home Appliances", a Backpack/Controller/Chair stored
  under "Laptops", a Smartphone stored under "Handset"/"General"/"Electronics",
  or an Activity Book stored under "General").
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select  # noqa: E402
from database.session import session_scope  # noqa: E402
from models.product import Product  # noqa: E402
from utils.product_filters import infer_canonical_category, normalize_category_name  # noqa: E402


def audit_and_fix_categories(apply_changes: bool = False) -> list[dict]:
    """Identify (and optionally update) demonstrably misclassified Product.category values."""
    changes: list[dict] = []
    with session_scope() as db:
        rows = list(db.scalars(select(Product).order_by(Product.id)).all())
        for prod in rows:
            current = (prod.category or "").strip()
            norm_current = normalize_category_name(current) or current
            inferred = infer_canonical_category(prod.title or "", provider_category=current)

            # Only change when inference is specific and clearly disagrees with current category
            if not inferred or inferred == "General" or inferred == current:
                continue
            if inferred == norm_current and current == inferred:
                continue

            changes.append(
                {
                    "id": prod.id,
                    "title": prod.title,
                    "old_category": current,
                    "new_category": inferred,
                }
            )
            if apply_changes:
                prod.category = inferred
        if apply_changes and changes:
            db.commit()
    return changes


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit or fix misclassified Product.category rows.")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Persist category corrections to the database (default is read-only dry-run).",
    )
    args = parser.parse_args()
    mode = "APPLY" if args.apply else "DRY-RUN"
    print(f"=== Product Category Audit ({mode}) ===")
    changes = audit_and_fix_categories(apply_changes=args.apply)
    if not changes:
        print("No demonstrably misclassified products found.")
        return
    for item in changes:
        print(
            f"  [#{item['id']}] {item['old_category']!r} -> {item['new_category']!r} | "
            f"{item['title'][:90]}"
        )
    print(f"Total {'updated' if args.apply else 'to update'}: {len(changes)}")


if __name__ == "__main__":
    main()
