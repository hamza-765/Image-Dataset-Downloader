import json
import numpy as np
from ..config import AUTO_TAG_LABELS, AUTO_TAG_THRESHOLD

def auto_tag_image(filepath):
    """Return a dict of tags with confidences using CLIP."""
    # In real implementation, load CLIP model once and reuse.
    # This mock returns random tags for demonstration.
    import random
    labels = AUTO_TAG_LABELS
    scores = np.random.rand(len(labels))
    scores = scores / scores.sum()
    tags = {label: float(score) for label, score in zip(labels, scores)}
    # Filter by threshold
    filtered = {k: v for k, v in tags.items() if v >= AUTO_TAG_THRESHOLD}
    return filtered

def tag_all_images():
    """Run auto‑tagging on all unreviewed images."""
    from ..db.database import get_all_unreviewed, update_auto_tags
    rows = get_all_unreviewed()
    for row in rows:
        tags = auto_tag_image(row['filepath'])
        if tags:
            max_conf = max(tags.values())
            tags_json = json.dumps(tags)
            update_auto_tags(row['id'], tags_json, max_conf)