import sys
from PyQt6.QtWidgets import (
    QMainWindow, QApplication, QVBoxLayout, QWidget, QLabel,
    QHBoxLayout, QPushButton, QStatusBar, QMenuBar, QMenu,
    QProgressBar, QMessageBox, QFileDialog
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QKeyEvent, QPixmap, QAction

from gui.image_grid import ImageGrid
from db.database import get_all_unreviewed, update_status
from config import HOTKEY_KEEP, HOTKEY_DISCARD, HOTKEY_NEXT, HOTKEY_PREV
from gui.workers import DeduplicationWorker, AutoTagWorker, ParquetExportWorker  # new imports


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Image Curator")
        self.setGeometry(100, 100, 1200, 800)

        # Load images from DB (only unreviewed)
        self.images = list(get_all_unreviewed())
        self.current_index = 0

        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # Info bar (shows current count)
        self.info_label = QLabel()
        layout.addWidget(self.info_label)

        # Thumbnail grid
        self.grid = ImageGrid(self.images)
        layout.addWidget(self.grid)

        # Bottom buttons (optional)
        btn_layout = QHBoxLayout()
        self.keep_btn = QPushButton("Keep (Space)")
        self.discard_btn = QPushButton("Discard (Del)")
        self.export_btn = QPushButton("Export to Parquet")  # new
        self.keep_btn.clicked.connect(self.keep_current)
        self.discard_btn.clicked.connect(self.discard_current)
        self.export_btn.clicked.connect(self.export_curated)
        btn_layout.addWidget(self.keep_btn)
        btn_layout.addWidget(self.discard_btn)
        btn_layout.addWidget(self.export_btn)
        layout.addLayout(btn_layout)

        # Status bar with progress bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.status_bar.addPermanentWidget(self.progress_bar)
        self.status_label = QLabel("Ready")
        self.status_bar.addWidget(self.status_label)

        # Setup menu bar
        self.setup_menu()

        # Optionally run dedup and auto-tag in background after window shows
        self.run_preprocessing()

        self.update_info()

    def setup_menu(self):
        menubar = self.menuBar()
        process_menu = menubar.addMenu("Process")
        dedup_action = QAction("Find Duplicates", self)
        dedup_action.triggered.connect(self.run_deduplication)
        tag_action = QAction("Auto‑Tag Images", self)
        tag_action.triggered.connect(self.run_auto_tag)
        process_menu.addAction(dedup_action)
        process_menu.addAction(tag_action)

        export_menu = menubar.addMenu("Export")
        export_action = QAction("Export to Parquet...", self)
        export_action.triggered.connect(self.export_curated)
        export_menu.addAction(export_action)

    def run_preprocessing(self):
        """Run dedup and auto-tag in background (optional)."""
        if self.images:
            self.run_deduplication()
            # auto-tag can be run after dedup, or simultaneously
            # self.run_auto_tag()

    def run_deduplication(self):
        """Start deduplication worker."""
        # Mark that we are processing
        self.status_label.setText("Finding duplicates...")
        self.progress_bar.setVisible(True)
        self.progress_bar.setMaximum(len(self.images))
        self.progress_bar.setValue(0)

        self.dedup_worker = DeduplicationWorker(self.images)
        self.dedup_worker.progress.connect(self.update_progress)
        self.dedup_worker.finished.connect(self.on_dedup_finished)
        self.dedup_worker.start()

    def run_auto_tag(self):
        """Start auto‑tagging worker."""
        self.status_label.setText("Auto‑tagging images...")
        self.progress_bar.setVisible(True)
        self.progress_bar.setMaximum(len(self.images))
        self.progress_bar.setValue(0)

        self.tag_worker = AutoTagWorker(self.images)
        self.tag_worker.progress.connect(self.update_progress)
        self.tag_worker.finished.connect(self.on_tag_finished)
        self.tag_worker.start()

    def export_curated(self):
        """Export kept images to Parquet using a worker."""
        # Ask user for output path
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Parquet File", "",
            "Parquet Files (*.parquet);;All Files (*)"
        )
        if not path:
            return

        # Disable buttons during export
        self.keep_btn.setEnabled(False)
        self.discard_btn.setEnabled(False)
        self.export_btn.setEnabled(False)

        self.status_label.setText(f"Exporting to {path}...")
        self.progress_bar.setVisible(True)
        self.progress_bar.setMaximum(0)  # indeterminate while counting
        self.progress_bar.setValue(0)

        self.export_worker = ParquetExportWorker(path)
        self.export_worker.progress.connect(self.update_export_progress)
        self.export_worker.finished.connect(self.on_export_finished)
        self.export_worker.start()

    def update_progress(self, current, total):
        """Generic progress handler."""
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(current)
        self.status_label.setText(f"Processing: {current}/{total}")

    def update_export_progress(self, current, total):
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(current)
        self.status_label.setText(f"Exporting: {current}/{total}")

    def on_dedup_finished(self):
        self.status_label.setText("Duplicate detection complete.")
        self.progress_bar.setVisible(False)
        # Reload images (duplicates marked as discard)
        self.refresh_images()
        # Optionally start auto‑tagging after dedup
        # self.run_auto_tag()

    def on_tag_finished(self):
        self.status_label.setText("Auto‑tagging complete.")
        self.progress_bar.setVisible(False)
        # Reload images to show tags in GUI? (if thumbnail widget displays tags)
        self.refresh_images()

    def on_export_finished(self, output_path):
        self.keep_btn.setEnabled(True)
        self.discard_btn.setEnabled(True)
        self.export_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.status_label.setText(f"Exported to {output_path}")
        QMessageBox.information(self, "Export Complete",
                                f"Dataset saved to {output_path}")

    def refresh_images(self):
        """Reload unreviewed images from DB and refresh grid."""
        self.images = list(get_all_unreviewed())
        self.current_index = 0
        self.grid.refresh(self.images)
        self.update_info()
        # Update progress bar max if still visible
        if self.progress_bar.isVisible():
            self.progress_bar.setMaximum(len(self.images))

    def update_info(self):
        self.info_label.setText(f"Image {self.current_index+1} of {len(self.images)}")

    def keep_current(self):
        if self.current_index < len(self.images):
            img_id = self.images[self.current_index]['id']
            update_status(img_id, 1)
            self.images.pop(self.current_index)
            self.grid.refresh(self.images)
            if self.current_index >= len(self.images):
                self.current_index = len(self.images) - 1
            self.update_info()
            self.grid.setCurrentIndex(self.current_index)

    def discard_current(self):
        if self.current_index < len(self.images):
            img_id = self.images[self.current_index]['id']
            update_status(img_id, 2)
            self.images.pop(self.current_index)
            self.grid.refresh(self.images)
            if self.current_index >= len(self.images):
                self.current_index = len(self.images) - 1
            self.update_info()
            self.grid.setCurrentIndex(self.current_index)

    def keyPressEvent(self, event: QKeyEvent):
        key = event.key()
        if key == HOTKEY_KEEP:
            self.keep_current()
        elif key == HOTKEY_DISCARD:
            self.discard_current()
        elif key == HOTKEY_NEXT:
            self.grid.setCurrentIndex(min(self.current_index + 1, len(self.images)-1))
        elif key == HOTKEY_PREV:
            self.grid.setCurrentIndex(max(self.current_index - 1, 0))
        else:
            super().keyPressEvent(event)