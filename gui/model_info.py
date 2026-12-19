"""Reusable widgets that display a model's details and statistics.

Used by the prediction page now, and by the comparison page later.
"""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QGridLayout, QLabel, QVBoxLayout, QWidget

from gui.workers import run_async

MISSING = "—"


def fmt_percent(value) -> str:
    return MISSING if value is None else f"{value:.2%}"


def describe_architecture(arch: dict) -> str:
    """Turn the 'architecture' block of metadata.json into one readable line."""
    if not arch:
        return MISSING
    layers = arch.get("layers")
    if layers:  # neural network
        text = "Neural network " + "-".join(str(n) for n in layers)
        if arch.get("activation_function"):
            text += f" ({arch['activation_function']})"
        return text
    return ", ".join(f"{key}={value}" for key, value in arch.items())


def describe_test_set(test_set: dict) -> str:
    if not test_set:
        return MISSING
    n = test_set.get("n_samples")
    parts = []
    if n is not None:
        parts.append(f"{n:,} samples")
    if test_set.get("file"):
        parts.append(test_set["file"])
    return " · ".join(parts) or MISSING


def derive_metrics(metrics: dict) -> dict:
    """Metrics shown as tiles. F1 and accuracy are not stored in
    metrics.json, so they are computed from what is there."""
    precision = metrics.get("precision")
    recall = metrics.get("recall")

    f1 = None
    if precision is not None and recall is not None and precision + recall > 0:
        f1 = 2 * precision * recall / (precision + recall)

    accuracy = None
    matrix = metrics.get("confusion_matrix")
    if matrix:
        (tn, fp), (fn, tp) = matrix
        total = tn + fp + fn + tp
        accuracy = (tn + tp) / total if total else None

    return {
        "Precision": precision,
        "Recall": recall,
        "F1": f1,
        "Accuracy": accuracy,
        "PR-AUC": metrics.get("pr_auc"),
    }


class StatTile(QFrame):
    """A small box with a big number and a caption underneath."""

    def __init__(self, caption: str):
        super().__init__()
        self.setObjectName("tile")
        self.value_label = QLabel(MISSING)
        self.value_label.setObjectName("tileValue")
        caption_label = QLabel(caption)
        caption_label.setObjectName("tileLabel")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(2)
        layout.addWidget(self.value_label)
        layout.addWidget(caption_label)

    def set_value(self, text: str):
        self.value_label.setText(text)


class ModelInfoCard(QFrame):
    """Shows the details of ONE model version.

    Call load(model, version): the card fetches the data from the API by
    itself and redraws. It also knows how to show 'loading' and error
    messages, so pages using it do not have to.
    """

    INFO_ROWS = ["Dataset", "Framework", "Architecture", "Threshold", "Test set"]
    TILE_NAMES = ["Precision", "Recall", "F1", "Accuracy", "PR-AUC"]

    def __init__(self, api):
        super().__init__()
        self.api = api
        self._requested = None  # (model, version) we are waiting for
        self.setObjectName("card")

        # --- message shown instead of the content (loading, errors...) ---
        self.message_label = QLabel()
        self.message_label.setObjectName("hint")
        self.message_label.setAlignment(Qt.AlignCenter)
        self.message_label.setWordWrap(True)

        # --- the real content, built once; show_data() only changes texts ---
        self.content = QWidget()
        self.content.setObjectName("plain")
        content_layout = QVBoxLayout(self.content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(12)

        self.title_label = QLabel()
        self.title_label.setObjectName("cardTitle")
        content_layout.addWidget(self.title_label)

        # key / value rows
        self.row_values = {}
        info_grid = QGridLayout()
        info_grid.setHorizontalSpacing(16)
        info_grid.setVerticalSpacing(6)
        for i, key in enumerate(self.INFO_ROWS):
            key_label = QLabel(key)
            key_label.setObjectName("infoKey")
            value_label = QLabel()
            value_label.setObjectName("infoValue")
            value_label.setWordWrap(True)
            info_grid.addWidget(key_label, i, 0, Qt.AlignTop)
            info_grid.addWidget(value_label, i, 1)
            self.row_values[key] = value_label
        info_grid.setColumnStretch(1, 1)
        content_layout.addLayout(info_grid)

        # metric tiles, 3 per row
        self._add_caption(content_layout, "PERFORMANCE ON THE TEST SET")
        self.tiles = {name: StatTile(name) for name in self.TILE_NAMES}
        tiles_grid = QGridLayout()
        tiles_grid.setSpacing(8)
        for i, name in enumerate(self.TILE_NAMES):
            tiles_grid.addWidget(self.tiles[name], i // 3, i % 3)
        content_layout.addLayout(tiles_grid)

        # confusion matrix: [[TN, FP], [FN, TP]], rows = true class
        self._add_caption(content_layout, "CONFUSION MATRIX")
        self.matrix_headers = [QLabel(), QLabel(), QLabel(), QLabel()]
        self.matrix_cells = {}
        matrix_grid = QGridLayout()
        matrix_grid.setSpacing(6)
        for col in (0, 1):  # column headers
            header = self.matrix_headers[col]
            header.setObjectName("matrixHeader")
            header.setAlignment(Qt.AlignCenter)
            matrix_grid.addWidget(header, 0, col + 1)
        for row in (0, 1):
            header = self.matrix_headers[2 + row]  # row headers
            header.setObjectName("matrixHeader")
            matrix_grid.addWidget(header, row + 1, 0)
            for col in (0, 1):
                cell = QLabel(MISSING)
                cell.setObjectName("matrixCell")
                cell.setProperty("kind", "good" if row == col else "bad")
                cell.setAlignment(Qt.AlignCenter)
                matrix_grid.addWidget(cell, row + 1, col + 1)
                self.matrix_cells[(row, col)] = cell
        matrix_grid.setColumnStretch(1, 1)
        matrix_grid.setColumnStretch(2, 1)
        content_layout.addLayout(matrix_grid)
        content_layout.addStretch()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 20, 20, 20)
        outer.addWidget(self.message_label)
        outer.addWidget(self.content)

        self.show_message("Select a model to see its details.")

    @staticmethod
    def _add_caption(layout, text: str):
        label = QLabel(text)
        label.setObjectName("caption")
        layout.addWidget(label)

    # ---- public API of the widget ----
    def show_message(self, text: str):
        self.content.hide()
        self.message_label.setText(text)
        self.message_label.show()

    def load(self, model: str, version: str):
        """Fetch a version from the API and display it."""
        key = (model, version)
        self._requested = key
        self.show_message("Loading model details...")
        run_async(
            self.api.get_version, model, version,
            on_success=lambda data: self._on_loaded(key, data),
            on_error=lambda msg: self._on_failed(key, msg),
            owner=self,
        )

    def show_data(self, data: dict):
        metadata = data.get("metadata", {})
        metrics = data.get("metrics", {})

        self.title_label.setText(
            f"{metadata.get('name', MISSING)}  ·  v{metadata.get('version', MISSING)}"
        )

        dataset = metadata.get("dataset", MISSING)
        if metadata.get("split"):
            dataset += f" ({metadata['split']} split)"
        self.row_values["Dataset"].setText(dataset)
        self.row_values["Framework"].setText(metadata.get("framework", MISSING))
        self.row_values["Architecture"].setText(
            describe_architecture(metadata.get("architecture", {}))
        )
        self.row_values["Threshold"].setText(str(metadata.get("threshold", MISSING)))
        self.row_values["Test set"].setText(describe_test_set(metrics.get("test_set")))

        for name, value in derive_metrics(metrics).items():
            self.tiles[name].set_value(fmt_percent(value))

        classes = [c.capitalize() for c in metrics.get("classes", ["legit", "phishing"])]
        self.matrix_headers[0].setText(f"Predicted\n{classes[0]}")
        self.matrix_headers[1].setText(f"Predicted\n{classes[1]}")
        self.matrix_headers[2].setText(f"Actual {classes[0]}")
        self.matrix_headers[3].setText(f"Actual {classes[1]}")
        matrix = metrics.get("confusion_matrix")
        for (row, col), cell in self.matrix_cells.items():
            cell.setText(f"{matrix[row][col]:,}" if matrix else MISSING)

        self.message_label.hide()
        self.content.show()

    # ---- internal callbacks ----
    def _on_loaded(self, key, data):
        if key != self._requested:  # the user already picked something else
            return
        self.show_data(data)

    def _on_failed(self, key, message):
        if key != self._requested:
            return
        self.show_message(message)
