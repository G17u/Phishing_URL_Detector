from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget
)


class ActionCard(QFrame):
    """A box with a title, a description and a button.

    Defined once, used twice (predict and compare): this is the advantage
    of object-oriented widgets.
    """

    clicked = Signal()  # our own signal: "the user pressed the button"

    def __init__(self, title: str, text: str, button_text: str):
        super().__init__()
        self.setObjectName("card")  # picks up the QFrame#card style

        title_label = QLabel(title)
        title_label.setObjectName("cardTitle")
        text_label = QLabel(text)
        text_label.setObjectName("cardText")
        text_label.setWordWrap(True)  # wrap lines when space runs out

        button = QPushButton(button_text)
        button.setObjectName("primary")
        button.setCursor(Qt.PointingHandCursor)
        # Forwarding: when the inner button is pressed, emit our own signal.
        button.clicked.connect(self.clicked)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(10)
        layout.addWidget(title_label)
        layout.addWidget(text_label)
        layout.addStretch()  # a "spring" that pushes the button to the bottom
        layout.addWidget(button)


class HomePage(QWidget):
    # Public signals: the home page does NOT know what happens next,
    # it just announces what the user asked for.
    compare_requested = Signal()
    predict_requested = Signal()

    def __init__(self):
        super().__init__()

        title = QLabel("Phishing URL Detector")
        title.setObjectName("title")
        subtitle = QLabel("Estimate how likely a URL is to be phishing, "
                          "and compare the available models.")
        subtitle.setObjectName("subtitle")

        predict_card = ActionCard(
            "Prediction",
            "Pick a model, enter a URL and find out whether it looks suspicious.",
            "Analyze a URL",
        )
        compare_card = ActionCard(
            "Comparison",
            "Put different models and versions side by side and see how "
            "they perform on their test sets.",
            "Compare models",
        )
        predict_card.clicked.connect(self.predict_requested)
        compare_card.clicked.connect(self.compare_requested)

        cards = QHBoxLayout()  # horizontal layout: cards side by side
        cards.setSpacing(20)
        cards.addWidget(predict_card)
        cards.addWidget(compare_card)

        self.status_label = QLabel("Checking API...")
        self.status_label.setObjectName("hint")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(48, 48, 48, 32)
        layout.setSpacing(8)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(24)
        layout.addLayout(cards)  # a layout can contain other layouts
        layout.addStretch()
        layout.addWidget(self.status_label)

    def set_api_status(self, online: bool):
        if online:
            self.status_label.setText("● API connected")
            self.status_label.setStyleSheet("color: #16a34a;")
        else:
            self.status_label.setText("● API unreachable: start uvicorn")
            self.status_label.setStyleSheet("color: #dc2626;")
