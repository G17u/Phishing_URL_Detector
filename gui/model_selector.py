from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QGridLayout, QLabel, QWidget

from gui.workers import run_async


class ModelSelector(QWidget):
    """Two linked drop-downs: model, then one of that model's versions.

    Picking a model loads its versions; once a (model, version) pair is
    known the selector emits selection_changed(model, version).
    """

    selection_changed = Signal(str, str)  # model, version
    selection_cleared = Signal()          # no model available at all
    error_occurred = Signal(str)          # message for the user

    def __init__(self, api):
        super().__init__()
        self.api = api

        self.model_box = QComboBox()
        self.version_box = QComboBox()
        self.version_box.setEnabled(False)

        model_label = QLabel("Model")
        model_label.setObjectName("caption")
        version_label = QLabel("Version")
        version_label.setObjectName("caption")

        layout = QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setHorizontalSpacing(12)
        layout.setVerticalSpacing(4)
        layout.addWidget(model_label, 0, 0)
        layout.addWidget(version_label, 0, 1)
        layout.addWidget(self.model_box, 1, 0)
        layout.addWidget(self.version_box, 1, 1)
        layout.setColumnStretch(0, 3)
        layout.setColumnStretch(1, 1)

        # 'activated' fires ONLY when the user picks an item, not when the
        # code fills the box. That keeps "user chose" and "we loaded data"
        # as two separate things.
        self.model_box.activated.connect(self._on_model_chosen)
        self.version_box.activated.connect(self._on_version_chosen)

    # ---- public API ----
    def current_selection(self):
        """(model, version), or None if nothing is selected."""
        model = self.model_box.currentText()
        version = self.version_box.currentText()
        return (model, version) if model and version else None

    def reload(self):
        """Ask the API for the model list again, keeping the selection."""
        run_async(self.api.list_models,
                  on_success=self._models_loaded,
                  on_error=self.error_occurred.emit)

    # ---- user actions ----
    def _on_model_chosen(self, _index):
        self._load_versions(self.model_box.currentText())

    def _on_version_chosen(self, _index):
        self.selection_changed.emit(
            self.model_box.currentText(), self.version_box.currentText()
        )

    # ---- API results ----
    def _models_loaded(self, models: list):
        previous = self.model_box.currentText()
        self.model_box.clear()
        self.model_box.addItems(models)

        if not models:
            self.version_box.clear()
            self.version_box.setEnabled(False)
            self.selection_cleared.emit()
            return

        if previous in models:
            self.model_box.setCurrentText(previous)
        self._load_versions(self.model_box.currentText())

    def _load_versions(self, model: str):
        self.version_box.setEnabled(False)  # avoid picking while loading
        run_async(self.api.list_versions, model,
                  on_success=lambda versions: self._versions_loaded(model, versions),
                  on_error=self.error_occurred.emit)

    def _versions_loaded(self, model: str, versions: list):
        if model != self.model_box.currentText():
            return  # stale answer: the user already chose another model

        previous = self.version_box.currentText()
        self.version_box.clear()
        self.version_box.addItems(versions)
        self.version_box.setEnabled(bool(versions))

        if not versions:
            self.selection_cleared.emit()
            return

        # keep the old version if it still exists, otherwise the latest one
        if previous in versions:
            self.version_box.setCurrentText(previous)
        else:
            self.version_box.setCurrentIndex(len(versions) - 1)
        self.selection_changed.emit(model, self.version_box.currentText())
