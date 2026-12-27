"""Qt stylesheet shared by the main window and its child dialogs.

Selectors use widget object names and properties set in app.py and widgets.py;
keep those names in sync when changing either the widgets or the styles.
"""

STYLESHEET = """
QMainWindow, QWidget#page { background: #d4cfc5; color: #39352e; }
QScrollArea#app-scroll { border: 0; background: #d4cfc5; }
QScrollArea#section-navigation, QWidget#section-navigation-content {
    border: 0; background: #d4cfc5;
}
QFrame#section-navigation-line { border: 0; background: #b4a797; }
QFrame#section-navigation-divider { border: 0; background: #a99d8a; }
QToolButton#section-navigation-dot {
    border: 0; padding: 0; background: transparent; color: #a99d8a; font-size: 18px;
}
QToolButton#section-navigation-dot:hover { color: #804b3b; }
QToolButton#section-navigation-dot:checked { color: #985b48; }
QToolButton#section-navigation-dot:focus { border: 1px solid #985b48; border-radius: 13px; }
QLabel#section-navigation-label {
    padding: 5px 9px; border: 1px solid #a99d8a; border-radius: 4px;
    background: #ded9cf; color: #39352e; font-size: 12px;
}
QLabel { background: transparent; }
QLabel#brand-mark {
    min-width: 40px; max-width: 40px; min-height: 40px; max-height: 40px;
    border: 1px solid #c9c0b1; border-radius: 11px; background: #ded9cf;
    color: #985b48; font-size: 15px; font-weight: 800; qproperty-alignment: AlignCenter;
}
QLabel#brand-title { color: #39352e; font-size: 12px; font-weight: 750; letter-spacing: 1px; }
QDialog#generated-dialog, QMessageBox { background: #d4cfc5; color: #39352e; }
QLabel#dialog-title { color: #39352e; font-size: 20px; font-weight: 720; }
QLabel#dialog-filename { color: #594e40; font-size: 13px; font-weight: 700; }
QLabel#dialog-folder-title { color: #594e40; font-size: 12px; font-weight: 700; }
QLabel#dialog-folder { color: #39352e; font-size: 12px; }
QLabel#layout-status { color: #6b6051; font-size: 12px; }
QLabel#layout-status[kind="success"] { color: #2a8062; }
QLabel#layout-status[kind="error"] { color: #ae4239; }
QLabel#eyebrow { color: #786b58; font-size: 10px; font-weight: 750; letter-spacing: 1px; }
QLabel#muted-copy { color: #6b6051; font-size: 12px; }
QLabel#section-heading { color: #39352e; font-size: 20px; font-weight: 720; }
QFrame#card { border: 1px solid #c9c0b1; border-radius: 9px; background: #ded9cf; }
QLabel#card-heading { color: #39352e; font-size: 14px; font-weight: 720; }
QLabel#key-count {
    color: #6b6051; font-size: 10px; font-weight: 700; padding: 4px 8px;
}
QFrame#keyboard-preview {
    border: 1px solid #c9c0b1; border-radius: 7px; background: #ded9cf;
}
QLabel#keycap {
    border: 1px solid #a99d8a; border-bottom: 2px solid #8e7e65;
    border-radius: 4px; background: #beb5a5; color: #39352e;
    font-family: Menlo, Consolas, monospace; font-size: 12px;
}
QToolButton#keys-toggle {
    padding: 6px 4px; border: 0; background: transparent;
    color: #594e40; font-size: 13px; font-weight: 600;
}
QToolButton#keys-toggle:hover { color: #804b3b; background: #e4ded4; border-radius: 4px; }
QLabel#helper-copy { color: #6b6051; font-size: 11px; }
QLabel#field-label { color: #594e40; font-size: 12px; font-weight: 650; }
QLineEdit {
    min-height: 36px; padding: 0 10px; border: 1px solid #a69780;
    border-radius: 6px; background: #ded9cf; color: #39352e; font-size: 12px;
}
QLineEdit#key-input {
    min-height: 24px; max-height: 24px; padding: 0 6px;
    border: 1px solid #a69780; border-radius: 6px;
    background: #ded9cf; font-family: Menlo, Consolas, monospace;
    font-size: 13px; font-weight: 700;
}
QLineEdit#key-input:disabled {
    background: #c9c4bb; color: #888278; border-color: #b7afa2;
}
QLineEdit:focus, QLineEdit#key-input:focus {
    border: 2px solid #a57867; background: #e3ded4;
}
QPushButton {
    min-height: 36px; padding: 0 12px; border: 1px solid #d2c5ac;
    border-radius: 7px; background: #ded9cf; color: #594e40; font-size: 12px; font-weight: 700;
}
QPushButton:hover { border-color: #bcac90; background: #d7d1c6; }
QPushButton#quiet-button { min-height: 34px; padding: 0 11px; }
QPushButton#primary-button {
    min-height: 44px; padding: 0 16px; border: 0; border-radius: 8px;
    background: #985b48; color: #f1ece3; font-size: 13px; font-weight: 750;
}
QPushButton#primary-button:hover { background: #804b3b; }
QPushButton#primary-button:disabled { background: #b2988c; }
QFrame#binding-list { border: 1px solid #c9c0b1; border-radius: 8px; background: #ded9cf; }
QLabel#category-heading {
    padding: 9px 16px; background: #6d6253; color: #f1ece3;
    font-size: 13px; font-weight: 700;
}
QToolButton#category-toggle {
    padding: 9px 16px; border: 0; background: #6d6253; color: #f1ece3;
    font-size: 13px; font-weight: 700; text-align: left;
}
QToolButton#category-toggle:hover { background: #807463; }
QLabel#category-group-heading {
    padding: 9px 16px; background: #d4cfc5; color: #594e40;
    font-size: 11px; font-weight: 700;
}
QWidget#category-group-header { background: #d4cfc5; }
QToolButton#category-group-action {
    padding: 4px 6px; border: 0; border-radius: 4px; background: transparent;
    color: #594e40; font-size: 11px; font-weight: 600;
}
QToolButton#category-group-action:hover { background: #e4ded4; color: #804b3b; }
QToolButton#category-reset {
    margin: 4px 16px; padding: 5px 10px; border: 1px solid #a69780; border-radius: 5px;
    background: #d4cfc5; color: #594e40; font-size: 11px; font-weight: 700;
}
QToolButton#category-reset:hover { background: #e4ded4; border-color: #804b3b; color: #804b3b; }
QLabel#category-description {
    padding: 3px 16px 8px; color: #6b6051; font-size: 11px;
}
QLabel#binding-subheading {
    padding: 8px 16px; background: #d4cfc5; color: #594e40;
    font-size: 12px; font-weight: 700;
}
QCheckBox {
    padding: 7px 16px; color: #594e40; font-size: 12px;
}
QFrame#binding-row { background: #ded9cf; border: 0; border-bottom: 1px solid #d0c8ba; }
QFrame#binding-row[editable="true"]:hover { background: #e8e3da; }
QFrame#binding-row[editable="true"][active="true"] { background: #e3ded4; }
QLabel#binding-name { color: #39352e; font-size: 13px; font-weight: 600; }
QLabel#combo-separator { color: #594e40; font-size: 13px; font-weight: 700; }
QLabel#status { color: #6b6051; font-size: 12px; }
QLabel#status[kind="success"] { color: #2a8062; }
QLabel#status[kind="error"] { color: #ae4239; }
QScrollBar:vertical { width: 4px; margin: 0; background: transparent; }
QScrollBar::handle:vertical { min-height: 24px; border-radius: 2px; background: #c7b89d; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { height: 4px; margin: 0; background: transparent; }
QScrollBar::handle:horizontal { min-width: 24px; border-radius: 2px; background: #c7b89d; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
"""
