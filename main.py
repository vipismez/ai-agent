import sys

from PyQt6.QtWidgets import QApplication

from ui.main_window import MainWindow
from utils.logger import setup_logger


def main() -> int:
    # 初始化日志后再创建 UI，确保启动阶段异常可追踪。
    setup_logger()
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
