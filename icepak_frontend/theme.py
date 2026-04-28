from __future__ import annotations

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication


def apply_workbench_palette(app: QApplication) -> None:
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor("#f2efe7"))
    palette.setColor(QPalette.WindowText, QColor("#16212b"))
    palette.setColor(QPalette.Base, QColor("#fffdf9"))
    palette.setColor(QPalette.AlternateBase, QColor("#f5f0e6"))
    palette.setColor(QPalette.ToolTipBase, QColor("#fffdf9"))
    palette.setColor(QPalette.ToolTipText, QColor("#16212b"))
    palette.setColor(QPalette.Text, QColor("#16212b"))
    palette.setColor(QPalette.Button, QColor("#e7dfd0"))
    palette.setColor(QPalette.ButtonText, QColor("#16212b"))
    palette.setColor(QPalette.Highlight, QColor("#0b6e69"))
    palette.setColor(QPalette.HighlightedText, QColor("#f7fbfa"))
    app.setPalette(palette)


def workbench_style_sheet() -> str:
    return """
    QMainWindow {
        background: #f2efe7;
    }
    QMenuBar {
        background: #e3dac8;
        color: #16212b;
        border-bottom: 1px solid #c8bba4;
    }
    QMenuBar::item:selected,
    QMenu::item:selected {
        background: #d3e7e1;
    }
    QToolBar {
        background: #ece4d6;
        spacing: 8px;
        padding: 6px;
        border: none;
        border-bottom: 1px solid #c8bba4;
    }
    QWidget#commandBar {
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #efe6d7, stop:1 #e4dccb);
        border-bottom: 1px solid #c8bba4;
    }
    QDockWidget::title {
        background: #d8cfbf;
        color: #16212b;
        text-align: left;
        padding: 8px 10px;
        border-bottom: 1px solid #c8bba4;
    }
    QWidget#viewportSurface,
    QWidget#propertySurface,
    QWidget#taskSurface {
        background: #fffdf9;
    }
    QFrame#panelCard {
        background: #fffdf9;
        border: 1px solid #d8cfbf;
        border-radius: 14px;
    }
    QTreeWidget,
    QTableWidget,
    QPlainTextEdit,
    QListWidget,
    QComboBox,
    QSpinBox {
        background: #fffdf9;
        border: 1px solid #d8cfbf;
        selection-background-color: #cde4de;
        selection-color: #16212b;
    }
    QMenu {
        background: #fffdf9;
        color: #16212b;
        border: 1px solid #d8cfbf;
    }
    QMenu::item:selected {
        background: #d3e7e1;
    }
    QTabWidget::pane {
        border: 1px solid #d8cfbf;
        background: #fffdf9;
    }
    QTabBar::tab {
        background: #e8dfcf;
        color: #304552;
        padding: 8px 14px;
        border: 1px solid #d3c8b5;
        border-bottom: none;
        border-top-left-radius: 8px;
        border-top-right-radius: 8px;
        margin-right: 4px;
    }
    QTabBar::tab:selected {
        background: #fffdf9;
        color: #16212b;
    }
    QLabel#heroTitle {
        font-size: 26px;
        font-weight: 700;
        color: #16212b;
    }
    QLabel#heroSubtitle,
    QLabel#sectionCaption {
        color: #48606e;
    }
    QLabel#statusChip {
        border-radius: 10px;
        background: #d3e7e1;
        color: #124845;
        padding: 4px 10px;
        font-weight: 600;
    }
    QPushButton {
        background: #d6cab3;
        color: #16212b;
        border: 1px solid #b9ab92;
        border-radius: 8px;
        padding: 7px 12px;
    }
    QPushButton:hover {
        background: #ccbea4;
    }
    QPushButton#accentButton {
        background: #0b6e69;
        color: #f6fbfa;
        border-color: #0b6e69;
    }
    QPushButton#accentButton:hover {
        background: #0a615d;
    }
    QLineEdit {
        background: #fffdf9;
        border: 1px solid #d8cfbf;
        border-radius: 8px;
        padding: 6px 8px;
    }
    QHeaderView::section {
        background: #ece4d6;
        color: #16212b;
        border: 1px solid #d8cfbf;
        padding: 6px;
    }
    QSplitter::handle {
        background: #ddd1bc;
    }
    QStatusBar {
        background: #e9e1d2;
        border-top: 1px solid #c8bba4;
    }
    """