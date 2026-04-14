# gui/image_grid.py

from PyQt6.QtWidgets import QScrollArea, QWidget, QGridLayout, QSizePolicy
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize
from PyQt6.QtGui import QPixmap
from .thumbnail_widget import ThumbnailWidget
from .workers import ImageLoader   # <-- import from workers
import os
from ..config import THUMB_DIR

# No ImageLoader class definition here anymore

class ImageGrid(QScrollArea):
    def __init__(self, images, parent=None):
        super().__init__(parent)
        self.images = images
        self.thumb_widgets = []
        self.current_index = -1

        self.setWidgetResizable(True)
        self.container = QWidget()
        self.setWidget(self.container)
        self.layout = QGridLayout(self.container)

        self.load_thumbnails()

    def load_thumbnails(self):
        """Create placeholders and start loading threads."""
        self.thumb_widgets.clear()
        # Clear layout
        while self.layout.count():
            child = self.layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        self.loader_threads = []
        for i, img in enumerate(self.images):
            widget = ThumbnailWidget(img['id'], str(img['filepath']), i, parent=self)
            widget.clicked.connect(self.on_thumbnail_clicked)
            self.layout.addWidget(widget, i // 4, i % 4)
            self.thumb_widgets.append(widget)
            # Start loader thread
            loader = ImageLoader(img['filepath'], i)   # now from workers
            loader.finished.connect(self.on_thumbnail_loaded)
            loader.start()
            self.loader_threads.append(loader)

    def on_thumbnail_loaded(self, index, pixmap):
        if index < len(self.thumb_widgets):
            self.thumb_widgets[index].set_pixmap(pixmap)

    def on_thumbnail_clicked(self, index):
        self.setCurrentIndex(index)

    def setCurrentIndex(self, index):
        if 0 <= index < len(self.thumb_widgets):
            if self.current_index >= 0:
                self.thumb_widgets[self.current_index].set_selected(False)
            self.current_index = index
            self.thumb_widgets[index].set_selected(True)
            self.ensureWidgetVisible(self.thumb_widgets[index])

    def refresh(self, new_images):
        self.images = new_images
        self.load_thumbnails()