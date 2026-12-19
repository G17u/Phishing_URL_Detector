from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QLabel, QMainWindow, QPushButton, QStackedWidget, QVBoxLayout, QWidget
)

from gui.api_client import ApiClient
from gui.home_page import HomePage
from gui.predict_page import PredictPage
from gui.workers import run_async


class PlaceholderPage(QWidget):
    """Temporary page: replaced by the real one in the next step."""

    home_requested = Signal()

    def __init__(self, title: str):
        super().__init__()
        back = QPushButton("← Home")
        back.setObjectName("link")
        back.clicked.connect(self.home_requested)

        label = QLabel(title)
        label.setObjectName("title")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(48, 32, 48, 32)
        layout.addWidget(back)
        layout.addWidget(label)
        layout.addStretch()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Phishing URL Detector")
        self.resize(1100, 760)

        # One client for the whole app, shared with the pages.
        self.api = ApiClient()

        # The pages
        self.home_page = HomePage()
        self.predict_page = PredictPage(self.api)
        self.compare_page = PlaceholderPage("Comparison")

        # QStackedWidget: a pile of pages, only one visible at a time.
        self.stack = QStackedWidget()
        self.stack.addWidget(self.home_page)
        self.stack.addWidget(self.predict_page)
        self.stack.addWidget(self.compare_page)
        self.setCentralWidget(self.stack)

        # Navigation: page signals -> page switch
        self.home_page.predict_requested.connect(self.show_predict)
        self.home_page.compare_requested.connect(self.show_compare)
        self.predict_page.home_requested.connect(self.show_home)
        self.compare_page.home_requested.connect(self.show_home)

        # The health check runs in the background: no more frozen start-up.
        run_async(self.api.health, on_success=self.home_page.set_api_status)

    def show_home(self):
        self.stack.setCurrentWidget(self.home_page)

    def show_predict(self):
        self.stack.setCurrentWidget(self.predict_page)

    def show_compare(self):
        self.stack.setCurrentWidget(self.compare_page)
