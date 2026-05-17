import logging
import threading

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QInputDialog,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from core.config_store import ConfigStore
from core.file_processor import FileProcessor
from core.llm_client import LLMClient
from core.message_builder import build_messages
from core.search_client import SearchClient
from core.session_store import SessionStore
from models.config import AppConfig
from ui.attachment_panel import AttachmentPanel
from ui.chat_panel import ChatPanel
from ui.config_dialog import ConfigDialog

logger = logging.getLogger(__name__)


class _Signals(QObject):
    stream_token = pyqtSignal(str)
    stream_done = pyqtSignal(str)
    stream_error = pyqtSignal(str)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("本地 AI Agent")
        self.resize(1200, 760)

        self.config_store = ConfigStore()
        self.config = self.config_store.load()
        self.session_store = SessionStore()
        self.file_processor = FileProcessor()

        self.current_session_id = self._ensure_first_session()
        self._attachments: list[str] = []
        self._stop_event = threading.Event()
        self._is_generating = False

        self.signals = _Signals()
        self.signals.stream_token.connect(self._on_stream_token)
        self.signals.stream_done.connect(self._on_stream_done)
        self.signals.stream_error.connect(self._on_stream_error)

        self._assistant_buffer = ""
        self._build_ui()
        self._load_sessions()
        self._load_messages_to_ui()

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)

        self.chat_panel = ChatPanel()
        self.chat_panel.send_clicked.connect(self.send_question)
        self.chat_panel.new_chat_clicked.connect(self.create_new_session)
        self.chat_panel.stop_clicked.connect(self.stop_generation)

        self.attachment_panel = AttachmentPanel()
        self.attachment_panel.attachments_changed.connect(self._on_attachments_changed)

        self.session_list = QListWidget()
        self.session_list.itemClicked.connect(self._switch_session)
        self.session_search = QLineEdit()
        self.session_search.setPlaceholderText("搜索会话标题")
        self.session_search.textChanged.connect(self._filter_sessions)

        self.rename_session_btn = QPushButton("重命名")
        self.rename_session_btn.clicked.connect(self.rename_current_session)
        self.delete_session_btn = QPushButton("删除")
        self.delete_session_btn.clicked.connect(self.delete_current_session)

        self.config_btn = QPushButton("配置 API")
        self.config_btn.clicked.connect(self.open_config_dialog)

        left = QWidget()
        left_layout = QVBoxLayout()
        left_layout.addWidget(self.session_search)
        left_layout.addWidget(self.session_list)
        left_layout.addWidget(self.rename_session_btn)
        left_layout.addWidget(self.delete_session_btn)
        left_layout.addWidget(self.config_btn)
        left.setLayout(left_layout)

        right = QWidget()
        right_layout = QVBoxLayout()
        right_layout.addWidget(self.attachment_panel)
        right.setLayout(right_layout)

        splitter = QSplitter()
        splitter.addWidget(left)
        splitter.addWidget(self.chat_panel)
        splitter.addWidget(right)
        splitter.setSizes([220, 720, 260])

        layout = QHBoxLayout()
        layout.addWidget(splitter)
        root.setLayout(layout)

    def _ensure_first_session(self) -> int:
        sessions = self.session_store.list_sessions()
        if sessions:
            return int(sessions[0]["id"])
        return self.session_store.create_session("默认会话")

    def _load_sessions(self) -> None:
        keyword = self.session_search.text().strip() if hasattr(self, "session_search") else ""
        sessions = self.session_store.search_sessions(keyword)
        self.session_list.clear()
        for item in sessions:
            self.session_list.addItem(f"{item['id']}: {item['title']}")

        for i in range(self.session_list.count()):
            text = self.session_list.item(i).text()
            sid = int(text.split(":", 1)[0])
            if sid == self.current_session_id:
                self.session_list.setCurrentRow(i)
                break

    def _load_messages_to_ui(self) -> None:
        self.chat_panel.messages_box.clear()
        for msg in self.session_store.get_messages(self.current_session_id):
            if msg["role"] == "user":
                self.chat_panel.add_user_message(msg["content"])
            elif msg["role"] == "assistant":
                self.chat_panel.messages_box.append(f"\n助手: {msg['content']}")

    def _switch_session(self, item) -> None:
        text = item.text()
        session_id = int(text.split(":", 1)[0])
        self.current_session_id = session_id
        self._load_messages_to_ui()

    def _filter_sessions(self, _text: str) -> None:
        self._load_sessions()

    def create_new_session(self) -> None:
        new_id = self.session_store.create_session("新会话")
        self.current_session_id = new_id
        self._load_sessions()
        self.chat_panel.messages_box.clear()

    def rename_current_session(self) -> None:
        current = self.session_store.get_session(self.current_session_id)
        if not current:
            return
        title, ok = QInputDialog.getText(
            self,
            "重命名会话",
            "请输入新标题:",
            text=current["title"],
        )
        if not ok:
            return
        self.session_store.rename_session(self.current_session_id, title)
        self._load_sessions()

    def delete_current_session(self) -> None:
        if self.session_store.get_session(self.current_session_id) is None:
            return
        ans = QMessageBox.question(
            self,
            "删除会话",
            "确认删除当前会话及其消息吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if ans != QMessageBox.StandardButton.Yes:
            return
        self.session_store.delete_session(self.current_session_id)
        sessions = self.session_store.list_sessions()
        if not sessions:
            self.current_session_id = self.session_store.create_session("默认会话")
        else:
            self.current_session_id = int(sessions[0]["id"])
        self._load_sessions()
        self._load_messages_to_ui()

    def _on_attachments_changed(self, files: list[str]) -> None:
        self._attachments = files

    def open_config_dialog(self) -> None:
        dialog = ConfigDialog(self.config, self._test_connection, parent=self)
        if dialog.exec():
            self.config = dialog.get_config()
            self.config_store.save(self.config)
            self.chat_panel.add_system_message("配置已保存")

    def _test_connection(self, config: AppConfig) -> None:
        client = LLMClient(config.base_url, config.api_key, config.request_timeout)
        ok, message = client.test_connection(config.model)
        title = "测试结果"
        if ok:
            QMessageBox.information(self, title, message)
        else:
            QMessageBox.warning(self, title, message)

    def _prepare_attachments(self) -> list[dict]:
        processed: list[dict] = []
        total = len(self._attachments)
        ok_count = 0
        for idx, file_path in enumerate(self._attachments, start=1):
            file_name = file_path.rsplit("\\", 1)[-1]
            self.attachment_panel.set_processing(idx, total, file_name)
            try:
                processed.append(self.file_processor.process(file_path))
                ok_count += 1
            except Exception as exc:
                self.chat_panel.add_system_message(f"附件解析失败 {file_path}: {exc}")
        self.attachment_panel.mark_done(ok_count, total)
        return processed

    def _supports_image_url(self) -> bool:
        base = self.config.base_url.lower()
        model = self.config.model.lower()
        if "deepseek" in base or model.startswith("deepseek"):
            return False
        return True

    def send_question(self, text: str) -> None:
        if self._is_generating:
            self.chat_panel.add_system_message("上一次回复尚未结束，请先停止或等待完成")
            return
        if not self.config.api_key.strip():
            self.chat_panel.add_system_message("请先在配置中填写 API Key")
            return

        self._is_generating = True
        self._stop_event.clear()
        self.chat_panel.set_generating(True)
        history = self.session_store.get_messages(self.current_session_id)
        self.chat_panel.add_user_message(text)
        self.chat_panel.add_assistant_prefix()
        self._assistant_buffer = ""
        self.session_store.add_message(self.current_session_id, "user", text)
        attachments = self._prepare_attachments()

        search_results = []
        if self.config.enable_search:
            try:
                search_results = SearchClient(
                    provider=self.config.search_provider,
                    api_key=self.config.search_api_key,
                    timeout=self.config.request_timeout,
                ).search(text, count=3)
            except Exception as exc:
                logger.warning("搜索失败: %s", exc)
                self.chat_panel.add_system_message(f"联网搜索失败: {exc}")

        messages = build_messages(
            text,
            history,
            attachments,
            search_results,
            allow_image_url=self._supports_image_url(),
        )

        client = LLMClient(self.config.base_url, self.config.api_key, self.config.request_timeout)

        def _run() -> None:
            try:
                for token in client.stream_chat(
                    self.config.model,
                    messages,
                    should_stop=self._stop_event.is_set,
                ):
                    self.signals.stream_token.emit(token)
                self.signals.stream_done.emit(self._assistant_buffer)
            except Exception as exc:
                self.signals.stream_error.emit(str(exc))

        threading.Thread(target=_run, daemon=True).start()

    def _on_stream_token(self, token: str) -> None:
        self._assistant_buffer += token
        self.chat_panel.append_stream_text(token)

    def _on_stream_done(self, content: str) -> None:
        if content.strip():
            self.session_store.add_message(self.current_session_id, "assistant", content)
        self._attachments = []
        self.attachment_panel.clear_files()
        self._is_generating = False
        self.chat_panel.set_generating(False)
        self._load_sessions()

    def _on_stream_error(self, message: str) -> None:
        self.chat_panel.add_system_message(f"请求失败: {message}")
        self._is_generating = False
        self.chat_panel.set_generating(False)

    def stop_generation(self) -> None:
        if not self._is_generating:
            return
        self._stop_event.set()
        self.chat_panel.add_system_message("已请求停止生成，正在结束当前响应...")
