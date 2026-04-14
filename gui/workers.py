import os
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QPixmap
from config import THUMB_DIR   # new

class ImageLoader(QThread):
    """Thread to load a thumbnail from disk or generate it."""
    finished = pyqtSignal(int, QPixmap)  # index, pixmap

    def __init__(self, filepath, index, thumbnail_size=(200,200)):
        super().__init__()
        self.filepath = filepath
        self.index = index
        self.thumbnail_size = thumbnail_size

    def run(self):
        # Check if thumbnail already exists in cache
        cache_path = THUMB_DIR / f"{os.path.basename(self.filepath)}_thumb.jpg"
        if cache_path.exists():
            pixmap = QPixmap(str(cache_path))
        else:
            # Load from full image and scale
            pixmap = QPixmap(self.filepath)
            if not pixmap.isNull():
                pixmap = pixmap.scaled(
                    self.thumbnail_size[0], self.thumbnail_size[1],
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
                pixmap.save(str(cache_path))
        self.finished.emit(self.index, pixmap)


class DeduplicationWorker(QThread):
    """
    Computes perceptual hashes for a list of images and marks duplicates.
    Emits progress signals to update the GUI.
    """
    progress = pyqtSignal(int, int)   # current, total
    finished = pyqtSignal()

    def __init__(self, image_rows):
        """
        image_rows: list of database Row objects with 'id' and 'filepath'
        """
        super().__init__()
        self.image_rows = image_rows

    def run(self):
        total = len(self.image_rows)
        phash_map = {}
        for i, row in enumerate(self.image_rows):
            self.progress.emit(i + 1, total)
            phash = self._compute_phash(row['filepath'])
            if phash:
                update_phash(row['id'], phash)
                if phash in phash_map:
                    # Duplicate found – mark current as discard (status=2)
                    from ..db.database import update_status
                    update_status(row['id'], 2)
                else:
                    phash_map[phash] = row['id']
        self.finished.emit()

    def _compute_phash(self, filepath):
        try:
            img = Image.open(filepath)
            phash = str(imagehash.phash(img))
            return phash
        except Exception:
            return None


class AutoTagWorker(QThread):
    """
    Runs a zero‑shot classifier (CLIP) on a list of images.
    Updates the database with tags and confidences.
    """
    progress = pyqtSignal(int, int)
    finished = pyqtSignal()

    def __init__(self, image_rows, model=None):
        super().__init__()
        self.image_rows = image_rows
        # For real implementation, you would load the model once and reuse.
        # Here we keep a placeholder.
        self.model = model

    def run(self):
        total = len(self.image_rows)
        for i, row in enumerate(self.image_rows):
            self.progress.emit(i + 1, total)
            tags = self._auto_tag_image(row['filepath'])
            if tags:
                max_conf = max(tags.values())
                tags_json = json.dumps(tags)
                update_auto_tags(row['id'], tags_json, max_conf)
        self.finished.emit()

    def _auto_tag_image(self, filepath):
        """
        Replace this mock with real CLIP inference.
        """
        import random
        labels = AUTO_TAG_LABELS
        scores = np.random.rand(len(labels))
        scores = scores / scores.sum()
        tags = {label: float(score) for label, score in zip(labels, scores)}
        filtered = {k: v for k, v in tags.items() if v >= AUTO_TAG_THRESHOLD}
        return filtered


class ParquetExportWorker(QThread):
    """
    Exports the curated images (status=1) to a Parquet file.
    """
    progress = pyqtSignal(int, int)
    finished = pyqtSignal(str)   # output file path

    def __init__(self, output_path):
        super().__init__()
        self.output_path = output_path

    def run(self):
        import pandas as pd
        import pyarrow as pa
        import pyarrow.parquet as pq
        from ..db.database import get_connection
        from ..config import PARQUET_COMPRESSION

        conn = get_connection()
        # Select only images with status=1 (keep)
        df = pd.read_sql_query(
            "SELECT id, filepath, width, height, auto_tags FROM images WHERE status = 1",
            conn
        )
        conn.close()

        total = len(df)
        image_bytes_list = []
        for i, row in df.iterrows():
            self.progress.emit(i + 1, total)
            with open(row['filepath'], 'rb') as f:
                image_bytes_list.append(f.read())
        df['image_bytes'] = image_bytes_list
        df.drop('filepath', axis=1, inplace=True)

        table = pa.Table.from_pandas(df)
        pq.write_table(table, self.output_path, compression=PARQUET_COMPRESSION)

        self.finished.emit(str(self.output_path))