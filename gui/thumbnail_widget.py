from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap, QPainter, QPen, QBrush
from config import RAW_DIR
from db.database import add_image

class ThumbnailWidget(QWidget):
    clicked = pyqtSignal(int)

    def __init__(self, image_id, filepath, index, parent=None):
        super().__init__(parent)
        self.image_id = image_id
        self.filepath = filepath
        self.index = index
        self.pixmap = None
        self.selected = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5,5,5,5)
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setMinimumSize(200,200)
        layout.addWidget(self.image_label)

        self.info_label = QLabel()
        self.info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.info_label)

        self.setFixedSize(210, 240)

    def set_pixmap(self, pixmap):
        self.pixmap = pixmap
        self.image_label.setPixmap(pixmap)
        # Optionally, load tags from DB and show them
        # For simplicity, just show image ID
        self.info_label.setText(f"ID: {self.image_id}")

    def set_selected(self, selected):
        self.selected = selected
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.selected:
            painter = QPainter(self)
            painter.setPen(QPen(Qt.GlobalColor.red, 3))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(self.rect().adjusted(1,1,-1,-1))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.index)