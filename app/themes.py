DARK_THEME = """
QMainWindow, QDialog, QDockWidget {
    background-color: #1e1e1e;
    color: #cccccc;
}
QMenuBar, QMenu {
    background-color: #252526;
    color: #cccccc;
    border: 1px solid #3f3f46;
}
QMenuBar::item:selected, QMenu::item:selected {
    background-color: #094771;
    color: #ffffff;
}
QToolBar {
    background-color: #2d2d2d;
    border-bottom: 1px solid #3f3f46;
    spacing: 4px;
    padding: 2px;
}
QToolButton {
    background-color: #333333;
    color: #ffffff;
    border: 1px solid #454545;
    border-radius: 3px;
    padding: 5px;
}
QToolButton:checked, QToolButton:pressed {
    background-color: #007acc;
    border-color: #0098ff;
}
QDockWidget::title {
    background-color: #252526;
    padding: 6px;
    font-weight: bold;
    border-bottom: 1px solid #3f3f46;
}
QListWidget, QTableWidget, QTreeWidget, QLineEdit, QSpinBox, QComboBox {
    background-color: #252526;
    color: #cccccc;
    border: 1px solid #3f3f46;
}
QStatusBar {
    background-color: #007acc;
    color: #ffffff;
}
"""

LIGHT_THEME = """
QMainWindow, QDialog, QDockWidget {
    background-color: #f3f3f3;
    color: #222222;
}
QMenuBar, QMenu {
    background-color: #e5e5e5;
    color: #222222;
    border: 1px solid #cccccc;
}
QMenuBar::item:selected, QMenu::item:selected {
    background-color: #0078d7;
    color: #ffffff;
}
QToolBar {
    background-color: #e8e8e8;
    border-bottom: 1px solid #cccccc;
    spacing: 4px;
    padding: 2px;
}
QToolButton {
    background-color: #ffffff;
    color: #222222;
    border: 1px solid #cccccc;
    border-radius: 3px;
    padding: 5px;
}
QToolButton:checked, QToolButton:pressed {
    background-color: #0078d7;
    color: #ffffff;
}
QDockWidget::title {
    background-color: #e0e0e0;
    padding: 6px;
    font-weight: bold;
}
QListWidget, QTableWidget, QTreeWidget, QLineEdit, QSpinBox, QComboBox {
    background-color: #ffffff;
    color: #222222;
    border: 1px solid #cccccc;
}
QStatusBar {
    background-color: #0078d7;
    color: #ffffff;
}
"""

HIGH_CONTRAST_THEME = """
QMainWindow, QDialog, QDockWidget, QMenuBar, QMenu, QToolBar, QListWidget, QLineEdit, QSpinBox {
    background-color: #000000;
    color: #ffff00;
    border: 2px solid #ffff00;
}
QToolButton {
    background-color: #000000;
    color: #ffff00;
    border: 2px solid #ffff00;
    padding: 5px;
}
QToolButton:checked {
    background-color: #ffff00;
    color: #000000;
}
QStatusBar {
    background-color: #ffff00;
    color: #000000;
    font-weight: bold;
}
"""

# Nazwa motywu (zapisywana w ustawieniach) -> arkusz stylów
THEMES = {
    "dark": DARK_THEME,
    "light": LIGHT_THEME,
    "contrast": HIGH_CONTRAST_THEME,
}


def apply_theme(app, theme_name: str):
    # Nieznana nazwa (np. z uszkodzonego pliku ustawień) -> motyw ciemny
    app.setStyleSheet(THEMES.get(theme_name, DARK_THEME))
