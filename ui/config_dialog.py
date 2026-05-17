from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from models.config import AppConfig


class ConfigDialog(QDialog):
    def __init__(self, config: AppConfig, test_callback, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("API 配置")
        self.setMinimumWidth(520)
        self._test_callback = test_callback

        self.base_url_edit = QLineEdit(config.base_url)
        self.api_key_edit = QLineEdit(config.api_key)
        self.api_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.model_edit = QLineEdit(config.model)
        self.search_provider_combo = QComboBox()
        self.search_provider_combo.addItems(["free", "google", "baidu", "bing"])
        idx = self.search_provider_combo.findText(config.search_provider)
        self.search_provider_combo.setCurrentIndex(0 if idx < 0 else idx)

        self.search_key_edit = QLineEdit(config.search_api_key)
        self.search_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.search_check = QCheckBox("启用联网搜索")
        self.search_check.setChecked(config.enable_search)

        self.timeout_spin = QSpinBox()
        self.timeout_spin.setRange(10, 180)
        self.timeout_spin.setValue(config.request_timeout)

        form = QFormLayout()
        form.addRow("Base URL", self.base_url_edit)
        form.addRow("API Key", self.api_key_edit)
        form.addRow("模型名", self.model_edit)
        form.addRow("搜索引擎", self.search_provider_combo)
        form.addRow("搜索 API Key（可选）", self.search_key_edit)
        form.addRow("请求超时(秒)", self.timeout_spin)
        form.addRow("", self.search_check)

        test_btn = QPushButton("测试连接")
        test_btn.clicked.connect(self._test)
        ok_btn = QPushButton("保存")
        ok_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)

        btn_row = QHBoxLayout()
        btn_row.addWidget(test_btn)
        btn_row.addStretch(1)
        btn_row.addWidget(ok_btn)
        btn_row.addWidget(cancel_btn)

        root = QVBoxLayout()
        root.addLayout(form)
        root.addLayout(btn_row)
        self.setLayout(root)

    def get_config(self) -> AppConfig:
        return AppConfig(
            base_url=self.base_url_edit.text().strip(),
            api_key=self.api_key_edit.text().strip(),
            model=self.model_edit.text().strip(),
            search_provider=self.search_provider_combo.currentText().strip(),
            search_api_key=self.search_key_edit.text().strip(),
            enable_search=self.search_check.isChecked(),
            request_timeout=self.timeout_spin.value(),
        )

    def _test(self) -> None:
        self._test_callback(self.get_config())
