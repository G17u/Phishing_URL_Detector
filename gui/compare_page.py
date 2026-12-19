from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QSizePolicy,
    QVBoxLayout, QWidget
)

from gui.catalog import ModelCatalog
from gui.model_info import ModelInfoCard
from gui.model_selector import ModelSelector


class CompareSection(QWidget):
    """One column of the comparison: a selector and the card below it."""

    WIDTH = 380

    changed = Signal()                # the chosen pair changed (or was lost)
    remove_requested = Signal(object)  # carries the section itself

    def __init__(self, api, catalog, excluded_provider):
        super().__init__()
        self.setObjectName("plain")
        self.setFixedWidth(self.WIDTH)

        self.title_label = QLabel()
        self.title_label.setObjectName("sectionTitle")

        self.remove_button = QPushButton("✕ Remove")
        self.remove_button.setObjectName("link")
        self.remove_button.setCursor(Qt.PointingHandCursor)
        # Hidden until a model is chosen, but keep its space so the headers
        # of all columns stay aligned.
        policy = self.remove_button.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        self.remove_button.setSizePolicy(policy)
        self.remove_button.hide()
        self.remove_button.clicked.connect(lambda: self.remove_requested.emit(self))

        header = QHBoxLayout()
        header.addWidget(self.title_label)
        header.addStretch()
        header.addWidget(self.remove_button)

        self.selector = ModelSelector(catalog, excluded_provider, start_empty=True)
        self.info_card = ModelInfoCard(api)
        self.info_card.show_message("Choose a model to add it to the comparison.")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        layout.addLayout(header)
        layout.addWidget(self.selector)
        layout.addWidget(self.info_card)

        self.selector.selection_changed.connect(self._on_selected)
        self.selector.selection_cleared.connect(self._on_cleared)
        self.selector.error_occurred.connect(self.info_card.show_message)

    def pair(self):
        """(model, version) shown by this column, or None if still empty."""
        return self.selector.current_selection()

    def set_number(self, number: int):
        self.title_label.setText(f"MODEL {number}")

    def _on_selected(self, model: str, version: str):
        self.info_card.load(model, version)
        self.remove_button.show()
        self.changed.emit()

    def _on_cleared(self, message: str):
        self.info_card.show_message(message)
        self.remove_button.hide()
        self.changed.emit()


class ComparePage(QWidget):
    home_requested = Signal()

    def __init__(self, api):
        super().__init__()
        self.api = api
        self.catalog = ModelCatalog(api)  # shared by all the columns
        self.sections: list[CompareSection] = []

        back = QPushButton("← Home")
        back.setObjectName("link")
        back.setCursor(Qt.PointingHandCursor)
        back.clicked.connect(self.home_requested)
        title = QLabel("Comparison")
        title.setObjectName("title")
        subtitle = QLabel("Choose a model: a new column opens, so you can keep "
                          "adding models and versions side by side.")
        subtitle.setObjectName("subtitle")

        # The columns live in a horizontal layout inside a scroll area: with
        # many models the page scrolls sideways instead of squeezing them.
        self.columns_container = QWidget()
        self.columns_container.setObjectName("plain")
        self.columns_layout = QHBoxLayout(self.columns_container)
        self.columns_layout.setContentsMargins(0, 8, 0, 8)
        self.columns_layout.setSpacing(20)
        self.columns_layout.addStretch()  # keeps columns packed on the left

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setWidget(self.columns_container)
        self._scroll_pending = False
        # rangeChanged fires when the scrollable width changes, i.e. when a
        # column has really been laid out: the right moment to scroll.
        self.scroll.horizontalScrollBar().rangeChanged.connect(self._on_range_changed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 24, 40, 28)
        layout.setSpacing(8)
        layout.addWidget(back)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(8)
        layout.addWidget(self.scroll, 1)

    def showEvent(self, event):
        super().showEvent(event)
        self.catalog.clear()  # new columns will see up-to-date models
        if not self.sections:
            self._add_section()

    # ---------- managing the columns ----------
    def _taken_pairs(self, asking: CompareSection) -> set:
        """Pairs chosen by every column except the one asking."""
        return {s.pair() for s in self.sections if s is not asking and s.pair()}

    def _add_section(self):
        section = CompareSection(self.api, self.catalog, excluded_provider=None)
        # the provider needs to know which section is asking:
        section.selector.excluded_provider = lambda: self._taken_pairs(section)
        section.changed.connect(lambda: self._on_section_changed(section))
        section.remove_requested.connect(self._remove_section)

        self.sections.append(section)
        # insert before the final stretch, aligned to the top
        self.columns_layout.insertWidget(
            self.columns_layout.count() - 1, section, 0, Qt.AlignTop
        )
        self._renumber()
        section.selector.reload()  # models come from the shared catalog
        self._scroll_pending = True  # scroll once the new column has a size

    def _on_section_changed(self, section: CompareSection):
        # 1. the other columns must not offer what this one now uses
        for other in self.sections:
            if other is not section:
                other.selector.refresh_exclusions()
        # 2. if the LAST column just got a model, open a new empty one
        if section is self.sections[-1] and section.pair():
            self._add_section()

    def _remove_section(self, section: CompareSection):
        self.sections.remove(section)
        self.columns_layout.removeWidget(section)
        section.deleteLater()

        for other in self.sections:  # what it used becomes available again
            other.selector.refresh_exclusions()
        if not self.sections or self.sections[-1].pair():
            self._add_section()
        self._renumber()

    def _renumber(self):
        for i, section in enumerate(self.sections, start=1):
            section.set_number(i)

    def _on_range_changed(self, _min, maximum):
        if self._scroll_pending:
            self._scroll_pending = False
            self.scroll.horizontalScrollBar().setValue(maximum)
