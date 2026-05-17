from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QKeyEvent
from PyQt6.QtWidgets import QApplication
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class ChatPanel(QWidget):
    send_clicked = pyqtSignal(str)
    new_chat_clicked = pyqtSignal()
    stop_clicked = pyqtSignal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)

        self.title = QLabel("AI Agent")
        self.messages_box = QTextEdit()
        self.messages_box.setReadOnly(True)

        self.input_box = QTextEdit()
        self.input_box.setPlaceholderText("请输入问题...")
        self.input_box.setFixedHeight(100)
        self.input_box.keyPressEvent = self._input_key_press_event

        self.send_btn = QPushButton("发送")
        self.send_btn.clicked.connect(self._send)
        self.stop_btn = QPushButton("停止生成")
        self.stop_btn.clicked.connect(self.stop_clicked.emit)
        self.stop_btn.setEnabled(False)
        self.copy_btn = QPushButton("复制最后回答")
        self.copy_btn.clicked.connect(self.copy_last_assistant_message)

        self.new_chat_btn = QPushButton("新建会话")
        self.new_chat_btn.clicked.connect(self.new_chat_clicked.emit)

        action_row = QHBoxLayout()
        action_row.addWidget(self.new_chat_btn)
        action_row.addWidget(self.copy_btn)
        action_row.addWidget(self.stop_btn)
        action_row.addStretch(1)
        action_row.addWidget(self.send_btn)

        root = QVBoxLayout()
        root.addWidget(self.title)
        root.addWidget(self.messages_box)
        root.addWidget(self.input_box)
        root.addLayout(action_row)
        self.setLayout(root)

    def _send(self) -> None:
        text = self.input_box.toPlainText().strip()
        if not text:
            return
        self.input_box.clear()
        self.send_clicked.emit(text)

    def _input_key_press_event(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not (
            event.modifiers() & Qt.KeyboardModifier.ShiftModifier
        ):
            self._send()
            return
        QTextEdit.keyPressEvent(self.input_box, event)

    def add_user_message(self, text: str) -> None:
        self.messages_box.append(f"\n你: {text}")

    def add_assistant_prefix(self) -> None:
        self.messages_box.append("\n助手: ")

    def append_stream_text(self, text: str) -> None:
        cursor = self.messages_box.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        cursor.insertText(text)
        self.messages_box.setTextCursor(cursor)
        self.messages_box.ensureCursorVisible()

    def add_system_message(self, text: str) -> None:
        self.messages_box.append(f"\n[系统] {text}")

    def set_generating(self, generating: bool) -> None:
        self.stop_btn.setEnabled(generating)
        self.send_btn.setEnabled(not generating)

    def copy_last_assistant_message(self) -> None:
        text = self.messages_box.toPlainText()
        marker = "\n助手: "
        idx = text.rfind(marker)
        if idx == -1:
            return
        content = text[idx + len(marker) :].strip()
        QApplication.clipboard().setText(content)
