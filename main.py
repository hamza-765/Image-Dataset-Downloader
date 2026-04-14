import sys
import asyncio
from PyQt6.QtWidgets import QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QMessageBox
from PyQt6.QtCore import Qt

# Relative imports from within the package
from .gui.main_window import MainWindow
from .db.database import init_db
from .processing.dedup import deduplicate_all
from .processing.auto_tag import tag_all_images
from .scraper.search_scraper import search_and_download


class DownloadSettingsDialog(QDialog):
    """Dialog to ask for character name and max number of images."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Download Settings")
        self.setModal(True)
        layout = QVBoxLayout(self)

        # Character name
        char_layout = QHBoxLayout()
        char_label = QLabel("Character name:")
        self.char_edit = QLineEdit()
        char_layout.addWidget(char_label)
        char_layout.addWidget(self.char_edit)
        layout.addLayout(char_layout)

        # Max images
        max_layout = QHBoxLayout()
        max_label = QLabel("Max images to download:")
        self.max_edit = QLineEdit()
        self.max_edit.setText("100")   # default
        max_layout.addWidget(max_label)
        max_layout.addWidget(self.max_edit)
        layout.addLayout(max_layout)

        # Buttons
        btn_layout = QHBoxLayout()
        ok_btn = QPushButton("OK")
        cancel_btn = QPushButton("Cancel")
        ok_btn.clicked.connect(self.accept)
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

    def get_settings(self):
        """Return (character_name, max_images) if valid, else (None, None)."""
        char = self.char_edit.text().strip()
        if not char:
            QMessageBox.warning(self, "Input Error", "Please enter a character name.")
            return None, None
        try:
            max_images = int(self.max_edit.text().strip())
            if max_images <= 0:
                raise ValueError
        except ValueError:
            QMessageBox.warning(self, "Input Error", "Max images must be a positive integer.")
            return None, None
        return char, max_images

def main():
    # Initialize DB
    init_db()

    # Create QApplication early
    app = QApplication(sys.argv)

    # Show settings dialog
    dialog = DownloadSettingsDialog()
    if dialog.exec() != QDialog.DialogCode.Accepted:
        print("Download cancelled.")
        sys.exit(0)

    character, max_images = dialog.get_settings()
    if not character:
        sys.exit(0)

    # Download images
    print(f"Searching and downloading up to {max_images} images for '{character}'...")
    asyncio.run(search_and_download(character, max_images=max_images))

    # Run processing steps (dedup and auto-tag)
    print("Computing perceptual hashes...")
    deduplicate_all()
    print("Running auto-tagging...")
    tag_all_images()

    # Launch curation GUI
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()