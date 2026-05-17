from pathlib import Path

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QFileDialog,
    QLabel,
    QListWidget,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class AttachmentPanel(QWidget):
    attachments_changed = pyqtSignal(list)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.files: list[str] = []

        self.title = QLabel("附件")
        self.list_widget = QListWidget()
        self.status_label = QLabel("状态: 空闲")
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)

        self.add_btn = QPushButton("添加附件")
        self.add_btn.clicked.connect(self._pick_files)

        self.clear_btn = QPushButton("清空附件")
        self.clear_btn.clicked.connect(self._clear_files)

        layout = QVBoxLayout()
        layout.addWidget(self.title)
        layout.addWidget(self.list_widget)
        layout.addWidget(self.status_label)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.add_btn)
        layout.addWidget(self.clear_btn)
        self.setLayout(layout)

    def _pick_files(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "选择附件",
            "",
            "支持文件 (*.jpg *.jpeg *.png *.webp *.gif *.txt *.md *.pdf *.docx *.xlsx *.csv)",
        )
        if not files:
            return
        for file_path in files:
            if file_path not in self.files:
                self.files.append(file_path)
                self.list_widget.addItem(Path(file_path).name)
        self.attachments_changed.emit(self.files)

    def _clear_files(self) -> None:
        self.files = []
        self.list_widget.clear()
        self.status_label.setText("状态: 空闲")
        self.progress_bar.setValue(0)
        self.attachments_changed.emit(self.files)

    def clear_files(self) -> None:
        self._clear_files()

    def set_processing(self, current: int, total: int, file_name: str) -> None:
        if total <= 0:
            self.progress_bar.setValue(0)
            self.status_label.setText("状态: 空闲")
            return
        percent = int((current / total) * 100)
        self.progress_bar.setValue(percent)
        self.status_label.setText(f"状态: 解析中 {current}/{total} - {file_name}")

    def mark_done(self, ok_count: int, total: int) -> None:
        self.progress_bar.setValue(100 if total > 0 else 0)
        if total > 0:
            self.status_label.setText(f"状态: 完成 {ok_count}/{total}")
        else:
            self.status_label.setText("状态: 空闲")
