from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QGridLayout, QLabel, QWidget


class ModelSelector(QWidget):
    """Two linked drop-downs: model, then one of that model's versions.

    Picking a model loads its versions; once a (model, version) pair is
    known the selector emits selection_changed(model, version).

    Options:
      excluded_provider: function returning the (model, version) pairs that
          must NOT be offered (used by the comparison page, so the same
          version cannot be added twice).
      start_empty: show nothing selected until the user picks a model,
          instead of automatically choosing the first one.
    """

    selection_changed = Signal(str, str)  # model, version
    selection_cleared = Signal(str)       # explanation for the user
    error_occurred = Signal(str)          # message for the user

    def __init__(self, catalog, excluded_provider=None, start_empty=False):
        super().__init__()
        self.catalog = catalog
        self.excluded_provider = excluded_provider
        self.start_empty = start_empty

        self.model_box = QComboBox()
        self.model_box.setPlaceholderText("Choose a model...")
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
        """(model, version), or None if nothing valid is selected."""
        if not self.version_box.isEnabled():  # versions still loading / none
            return None
        model = self.model_box.currentText()
        version = self.version_box.currentText()
        return (model, version) if model and version else None

    def reload(self):
        """Ask for the model list (the catalog may answer from memory)."""
        self.catalog.get_models(self._models_loaded, self.error_occurred.emit,
                                owner=self)

    def refresh_exclusions(self):
        """Re-apply the exclusion rule to the versions already on screen.
        No network: it works on the catalog's memory."""
        model = self.model_box.currentText()
        versions = self.catalog.cached_versions(model) if model else None
        if versions is not None:
            self._fill_versions(model, versions, emit=False)

    # ---- user actions ----
    def _on_model_chosen(self, _index):
        self._load_versions(self.model_box.currentText())

    def _on_version_chosen(self, _index):
        self.selection_changed.emit(
            self.model_box.currentText(), self.version_box.currentText()
        )

    # ---- results ----
    def _models_loaded(self, models: list):
        previous = self.model_box.currentText()
        self.model_box.clear()
        self.model_box.addItems(models)

        if not models:
            self.version_box.clear()
            self.version_box.setEnabled(False)
            self.selection_cleared.emit("No models available.")
            return

        if previous in models:
            self.model_box.setCurrentText(previous)
            self._load_versions(previous)
        elif self.start_empty:
            self.model_box.setCurrentIndex(-1)  # wait for the user
        else:
            # with a placeholder set, Qt does not auto-select the first item
            self.model_box.setCurrentIndex(0)
            self._load_versions(self.model_box.currentText())

    def _load_versions(self, model: str):
        self.version_box.setEnabled(False)  # avoid picking while loading
        self.catalog.get_versions(
            model,
            lambda versions: self._versions_loaded(model, versions),
            self.error_occurred.emit,
            owner=self,
        )

    def _versions_loaded(self, model: str, versions: list):
        if model != self.model_box.currentText():
            return  # stale answer: the user already chose another model
        self._fill_versions(model, versions, emit=True)

    def _fill_versions(self, model: str, versions: list, emit: bool):
        taken = self.excluded_provider() if self.excluded_provider else set()
        available = [v for v in versions if (model, v) not in taken]

        before = self.current_selection()
        previous = self.version_box.currentText()
        self.version_box.clear()
        self.version_box.addItems(available)
        self.version_box.setEnabled(bool(available))

        if not available:
            if emit or before is not None:
                if versions:
                    self.selection_cleared.emit(
                        "All versions of this model are already in the comparison."
                    )
                else:
                    self.selection_cleared.emit("This model has no valid versions.")
            return

        # keep the old version if it still exists, otherwise the latest one
        if previous in available:
            self.version_box.setCurrentText(previous)
        else:
            self.version_box.setCurrentIndex(len(available) - 1)

        if emit or self.current_selection() != before:
            self.selection_changed.emit(model, self.version_box.currentText())
