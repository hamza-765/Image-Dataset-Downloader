from PIL import Image
import imagehash
from ..db.database import update_phash

def compute_phash(filepath):
    try:
        img = Image.open(filepath)
        phash = str(imagehash.phash(img))
        return phash
    except Exception:
        return None

def deduplicate_all():
    """Compute phash for all images without one and mark near-duplicates."""
    from ..db.database import get_all_unreviewed  # careful: avoid circular import
    rows = get_all_unreviewed()
    phashes = {}
    for row in rows:
        phash = compute_phash(row['filepath'])
        if phash:
            update_phash(row['id'], phash)
            if phash in phashes:
                # Mark the current one as discard (or keep only first)
                update_status(row['id'], 2)   # discard
            else:
                phashes[phash] = row['id']