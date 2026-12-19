"""Look and feel of the whole app, written in QSS (very similar to CSS).

A selector like  QPushButton#primary  means "QPushButtons whose objectName
is 'primary'". In code: widget.setObjectName("primary").
A selector like  QLabel#verdict[level="ok"]  also checks a dynamic property,
set with widget.setProperty("level", "ok") (see set_level below).
"""

# Colors live in one place: change them here to re-theme the whole app.
BG = "#f4f6fb"
SURFACE = "#ffffff"
TEXT = "#1f2937"
MUTED = "#6b7280"
BORDER = "#e5e7eb"
ACCENT = "#4f46e5"
ACCENT_HOVER = "#4338ca"
OK = "#16a34a"
OK_BG = "#e8f6ed"
DANGER = "#dc2626"
DANGER_BG = "#fdecec"

APP_STYLE = f"""
QWidget {{
    background-color: {BG};
    color: {TEXT};
    font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
    font-size: 14px;
}}
QLabel, QWidget#plain {{ background: transparent; }}

/* ---- texts ---- */
QLabel#title        {{ font-size: 28px; font-weight: 700; }}
QLabel#subtitle     {{ font-size: 15px; color: {MUTED}; }}
QLabel#sectionTitle {{ font-size: 13px; font-weight: 700; color: {ACCENT};
                       letter-spacing: 1px; }}
QLabel#cardTitle    {{ font-size: 18px; font-weight: 600; }}
QLabel#cardText     {{ color: {MUTED}; }}
QLabel#caption      {{ font-size: 12px; font-weight: 600; color: {MUTED}; }}
QLabel#hint         {{ color: {MUTED}; }}
QLabel#infoKey      {{ color: {MUTED}; }}
QLabel#infoValue    {{ font-weight: 500; }}

/* ---- containers ---- */
QFrame#card {{
    background-color: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 14px;
}}
QFrame#tile {{
    background-color: {BG};
    border: none;
    border-radius: 10px;
}}
QLabel#tileValue {{ font-size: 20px; font-weight: 700; }}
QLabel#tileLabel {{ font-size: 12px; color: {MUTED}; }}

/* confusion matrix cells */
QLabel#matrixCell {{ border-radius: 8px; padding: 8px; font-weight: 600; }}
QLabel#matrixCell[kind="good"] {{ background-color: {OK_BG}; color: {OK}; }}
QLabel#matrixCell[kind="bad"]  {{ background-color: {DANGER_BG}; color: {DANGER}; }}
QLabel#matrixHeader {{ font-size: 12px; color: {MUTED}; }}

/* ---- inputs ---- */
QLineEdit, QComboBox {{
    background-color: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 8px 10px;
}}
QLineEdit:focus, QComboBox:focus {{ border-color: {ACCENT}; }}
QComboBox:disabled {{ color: {MUTED}; }}
QComboBox QAbstractItemView {{
    background-color: {SURFACE};
    border: 1px solid {BORDER};
    selection-background-color: {ACCENT};
    selection-color: white;
    outline: none;
}}

/* ---- buttons ---- */
QPushButton {{
    background-color: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 8px 16px;
}}
QPushButton:hover {{ border-color: {ACCENT}; color: {ACCENT}; }}

QPushButton#primary {{
    background-color: {ACCENT};
    color: white;
    border: none;
    font-weight: 600;
}}
QPushButton#primary:hover {{ background-color: {ACCENT_HOVER}; color: white; }}
QPushButton#primary:disabled {{ background-color: #c7c9f5; }}

QPushButton#link {{
    border: none;
    background: transparent;
    color: {MUTED};
    padding: 4px 0;
    text-align: left;
}}
QPushButton#link:hover {{ color: {ACCENT}; }}

/* ---- prediction result ---- */
QLabel#verdict {{ font-size: 22px; font-weight: 700; }}
QLabel#verdict[level="danger"] {{ color: {DANGER}; }}
QLabel#verdict[level="ok"]     {{ color: {OK}; }}
QLabel#verdict[level="idle"]   {{ color: {MUTED}; }}

QProgressBar#probBar {{ background-color: {BORDER}; border: none; border-radius: 5px; }}
QProgressBar#probBar::chunk {{ border-radius: 5px; background-color: {MUTED}; }}
QProgressBar#probBar[level="danger"]::chunk {{ background-color: {DANGER}; }}
QProgressBar#probBar[level="ok"]::chunk     {{ background-color: {OK}; }}

/* ---- scroll areas ---- */
QScrollArea {{ border: none; background: transparent; }}
QScrollBar:horizontal {{ height: 10px; background: transparent; margin: 0; }}
QScrollBar:vertical   {{ width: 10px;  background: transparent; margin: 0; }}
QScrollBar::handle:horizontal {{ background: #c9ccd6; border-radius: 5px; min-width: 30px; }}
QScrollBar::handle:vertical   {{ background: #c9ccd6; border-radius: 5px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
"""


def set_level(widget, level: str):
    """Change the dynamic property "level" and make Qt re-apply the style.

    Qt evaluates stylesheet selectors only when a widget is "polished", so
    after changing a property we must unpolish + polish it manually.
    """
    widget.setProperty("level", level)
    widget.style().unpolish(widget)
    widget.style().polish(widget)
