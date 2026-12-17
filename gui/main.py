import sys

from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout
)

class PredictionPage(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Phishing URL Detector")
        self.resize(500, 150)

        # 1. creo i widget
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Inserisci un URL")
        self.analyze_button = QPushButton("Analizza")
        self.result_label = QLabel("")

        # 2. li dispongo
        layout = QVBoxLayout()
        layout.addWidget(self.url_input)
        layout.addWidget(self.analyze_button)
        layout.addWidget(self.result_label)
        self.setLayout(layout)

        # 3. collego l'evento alla funzione
        self.analyze_button.clicked.connect(self.on_analyze)

    def on_analyze(self):
        url = self.url_input.text().strip()
        if not url:
            self.result_label.setText("Scrivi prima un URL")
            return
        self.result_label.setText(f"Hai scritto: {url}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = PredictionPage()
    window.show()
    sys.exit(app.exec())