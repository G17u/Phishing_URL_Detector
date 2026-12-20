from PySide6.QtWidgets import QMainWindow, QStackedWidget

from gui.api_client import ApiClient
from gui.compare_page import ComparePage
from gui.home_page import HomePage
from gui.predict_page import PredictPage
from gui.workers import run_async


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Phishing URL Detector")
        self.resize(1200, 780)

        # One client for the whole app, shared with the pages.
        self.api = ApiClient()

        # The pages
        self.home_page = HomePage()
        self.predict_page = PredictPage(self.api)
        self.compare_page = ComparePage(self.api)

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

        # The health check runs in the background: no frozen start-up.
        run_async(self.api.health, on_success=self.home_page.set_api_status)

    def show_home(self):
        self.stack.setCurrentWidget(self.home_page)
        # check status everytime the home page is accessed
        run_async(self.api.health, on_success=self.home_page.set_api_status)

    def show_predict(self):
        self.stack.setCurrentWidget(self.predict_page)

    def show_compare(self):
        self.stack.setCurrentWidget(self.compare_page)
