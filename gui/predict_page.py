from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QLineEdit, QProgressBar, QPushButton,
    QVBoxLayout, QWidget
)

from gui.catalog import ModelCatalog
from gui.model_info import ModelInfoCard
from gui.model_selector import ModelSelector
from gui.styles import set_level
from gui.workers import run_async


class PredictPage(QWidget):
    home_requested = Signal()

    def __init__(self, api):
        super().__init__()
        self.api = api

        # ---------- left column: choose a model ----------
        self.catalog = ModelCatalog(api)
        self.selector = ModelSelector(self.catalog)
        self.info_card = ModelInfoCard(api)

        left = QVBoxLayout()
        left.setSpacing(12)
        left.addWidget(self._section_title("1 · CHOOSE A MODEL"))
        left.addWidget(self.selector)
        left.addWidget(self.info_card, 1)  # stretch 1: takes the spare height

        # ---------- right column: enter a URL ----------
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("https://example.com/login?id=42")
        self.analyze_button = QPushButton("Analyze")
        self.analyze_button.setObjectName("primary")
        self.analyze_button.setCursor(Qt.PointingHandCursor)

        self.verdict_label = QLabel()
        self.verdict_label.setObjectName("verdict")
        self.detail_label = QLabel()
        self.detail_label.setObjectName("hint")
        self.detail_label.setWordWrap(True)
        self.prob_bar = QProgressBar()
        self.prob_bar.setObjectName("probBar")
        self.prob_bar.setRange(0, 1000)  # 0.1% resolution
        self.prob_bar.setTextVisible(False)
        self.prob_bar.setFixedHeight(10)

        result_card = QFrame()
        result_card.setObjectName("card")
        result_layout = QVBoxLayout(result_card)
        result_layout.setContentsMargins(20, 20, 20, 20)
        result_layout.setSpacing(10)
        result_layout.addWidget(self.verdict_label)
        result_layout.addWidget(self.prob_bar)
        result_layout.addWidget(self.detail_label)

        right = QVBoxLayout()
        right.setSpacing(12)
        right.addWidget(self._section_title("2 · CHECK A URL"))
        right.addWidget(self.url_input)
        right.addWidget(self.analyze_button)
        right.addSpacing(8)
        right.addWidget(result_card)
        right.addStretch()

        # ---------- page frame ----------
        back = QPushButton("← Home")
        back.setObjectName("link")
        back.setCursor(Qt.PointingHandCursor)
        back.clicked.connect(self.home_requested)
        title = QLabel("Prediction")
        title.setObjectName("title")

        columns = QHBoxLayout()
        columns.setSpacing(32)
        columns.addLayout(left, 3)   # the numbers are width ratios: 3 : 2
        columns.addLayout(right, 2)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 24, 40, 28)
        layout.setSpacing(12)
        layout.addWidget(back)
        layout.addWidget(title)
        layout.addLayout(columns, 1)

        # ---------- wiring ----------
        self.selector.selection_changed.connect(self.info_card.load)
        self.selector.selection_changed.connect(self._update_button)
        self.selector.selection_cleared.connect(self._on_selection_cleared)
        self.selector.error_occurred.connect(self._on_selector_error)
        self.url_input.textChanged.connect(self._update_button)
        self.url_input.returnPressed.connect(self.on_analyze)  # Enter key
        self.analyze_button.clicked.connect(self.on_analyze)

        self._show_idle()
        self._update_button()

    @staticmethod
    def _section_title(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("sectionTitle")
        return label

    # Qt calls showEvent every time the page becomes visible. Overriding it
    # (like overriding a method in Java) lets us refresh the model list, so
    # models added to models/ appear without restarting the app.
    def showEvent(self, event):
        super().showEvent(event)
        self.catalog.clear()  # forget cached lists: new models may exist
        self.selector.reload()

    # ---------- enabling / disabling ----------
    def _update_button(self, *_):
        """One place that decides whether the button is usable."""
        ready = bool(self.selector.current_selection()) and bool(
            self.url_input.text().strip()
        )
        self.analyze_button.setEnabled(ready and not self._busy)

    _busy = False

    def _set_busy(self, busy: bool):
        self._busy = busy
        self.analyze_button.setText("Analyzing..." if busy else "Analyze")
        self._update_button()

    # ---------- prediction ----------
    def on_analyze(self):
        selection = self.selector.current_selection()
        url = self.url_input.text().strip()
        if not self.analyze_button.isEnabled() or not selection:
            return  # e.g. Enter pressed while the button is disabled

        model, version = selection
        self._set_busy(True)
        run_async(self.api.predict, url, model, version,
                  on_success=self._show_result,
                  on_error=self._show_error)

    def _show_result(self, response: dict):
        self._set_busy(False)
        answer = response["answer"]
        probability = float(answer["probability"])
        level = "danger" if answer["is_phishing"] else "ok"

        self.verdict_label.setText(
            "Likely phishing" if answer["is_phishing"] else "Looks legitimate"
        )
        self.prob_bar.setValue(round(probability * 1000))
        self.detail_label.setText(
            f"Phishing probability: {probability:.1%}\n"
            f"Model: {response['requested_model']} · "
            f"{response['requested_model_version']}"
        )
        set_level(self.verdict_label, level)
        set_level(self.prob_bar, level)

    def _show_error(self, message: str):
        self._set_busy(False)
        self.verdict_label.setText("Could not analyze")
        self.prob_bar.setValue(0)
        self.detail_label.setText(message)
        set_level(self.verdict_label, "danger")
        set_level(self.prob_bar, "idle")

    def _show_idle(self):
        self.verdict_label.setText("No result yet")
        self.prob_bar.setValue(0)
        self.detail_label.setText("Pick a model, type a URL and press Analyze.")
        set_level(self.verdict_label, "idle")
        set_level(self.prob_bar, "idle")

    # ---------- selector events ----------
    def _on_selection_cleared(self, message: str):
        self.info_card.show_message(message)
        self._update_button()

    def _on_selector_error(self, message: str):
        self.info_card.show_message(message)
        self._update_button()
