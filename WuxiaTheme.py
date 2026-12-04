"""Paint the group battle application's ink landscape and decorative controls."""
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QByteArray, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import (
    QColor, QFont, QFontMetrics, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QPolygonF,
    QRadialGradient,
)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QFrame, QHeaderView, QLabel, QPushButton, QSizePolicy, QStyle, QStyleOptionButton, QWidget,
)

LANDSCAPE = Path(__file__).resolve().parent / "assets" / "moonlit-mountains.png"
PAPER = {
    "jade": ("#f2f7f3", "#e1ece9", "#b39c6b", "#fff7e2"),
    "ivory": ("#fffdf8", "#f4f0e7", "#b69e6d", "#fffaf0"),
    # Both camps share one cool paper; position and the label carry the side.
    "blue": ("#f2f7f5", "#e2ecea", "#a7bcb7", "#fff7e2"),
}
BANDS = {
    "jade": ("#1d4448", "#2b595e", "#37676a"),
    "blue": ("#2c5269", "#3c6d82", "#4d7d8f"),
}

STYLES = """
QWidget { color: #20343e; font-size: 14px; }
QMainWindow { background: #203e44; }
QFrame#shade { background: rgba(251, 248, 240, 242); border: 1px solid #d5c8a4; border-radius: 8px; }
QFrame#pinPanel { background: rgba(252, 254, 251, 96); border: 1px solid rgba(158, 180, 166, 125); border-radius: 8px; }
QFrame#vitalCard { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #fffef9, stop:1 #ecf1ec);
                    border: 1px solid #d8ceb4; border-radius: 9px; }
QFrame#vitalCard[kind="life"] { border-bottom: 1.5px solid #c7ad77; }
QFrame#vitalCard[kind="qi"] { border-bottom: 1.5px solid #7fa39c; }
QFrame#captainCard { background: rgba(231, 242, 243, 210); border: 1px solid #b5cbd0; border-radius: 7px; }
QFrame#captainCard[empty="true"] { background: rgba(244, 249, 248, 120); border: 1px dashed rgba(150, 176, 168, 135); }
QFrame#statBlock { background: rgba(240, 247, 242, 112); border: 1px solid rgba(198, 212, 199, 100); border-radius: 7px; }
QFrame#statDivider { background: rgba(176, 194, 182, 105); border: none; }
QLabel { background: transparent; }
QLabel#appTitle { font-size: 34px; font-weight: 500; color: #f3e4be; }
QLabel#saveName { color: #f3e8cd; font-size: 12.5px; }
QFrame#saveDock { background: rgba(19, 46, 51, 74); border: 1px solid rgba(204, 180, 121, 96); border-radius: 7px; }
QLabel#bandTitle { font-family: "STSong"; font-size: 18px; font-weight: 600; color: #fbf0d3; }
QLabel#bandSubTitle { font-family: "STSong"; font-size: 16px; font-weight: 600; color: #fbf0d3; }
QLabel#bandCount { color: #2c5264; background: rgba(255, 252, 244, 196);
                   border: 1px solid rgba(169, 148, 101, 135); border-radius: 8px;
                   padding: 1px 7px; font-size: 11px; }
QLabel#roleName { font-size: 42px; font-weight: 500; color: #1d241f; }
QLabel#roleNumber { color: #f1e4c2; background: rgba(8, 30, 34, 104); border: 1px solid rgba(218, 190, 130, 132);
                    border-radius: 6px; padding: 2px 9px; font-size: 11.5px; font-weight: 600; }
QLabel#section { font-family: "STSong"; font-size: 15px; font-weight: 600; color: #5c492e; }
QLabel#muted { color: #63757b; font-size: 13px; }
QLabel#mutedValue { color: #8b9897; font-size: 13.5px; }
QLabel#fieldValue { color: #22373e; font-size: 14px; }
QLabel#quiet { color: #7d7361; font-size: 12px; }
QLabel#numeric { font-family: "Consolas"; font-size: 19px; font-weight: 600; color: #203a43; }
QLabel#statNumber { font-family: "Consolas"; font-size: 15px; font-weight: 600; color: #1e3941; }
QLabel#statQuiet { font-family: "Consolas"; font-size: 13.5px; font-weight: 500; color: #2f4a50; }
QLabel#specialtyValue { color: #1e5b68; font-size: 14px; font-weight: 600; padding-left: 4px; }
QLabel#specialtyPower { color: #1e5b68; font-family: "Consolas"; font-size: 14px; font-weight: 600; padding-left: 4px; }
QLabel#captainTag { color: #fdf6e4; background: #36697c; border: 1px solid rgba(226, 202, 148, 120);
                    border-radius: 3px; padding: 1px 5px; font-size: 10.5px; }
QLabel#captainId { color: #6d7c7e; font-family: "Consolas"; font-size: 12px; }
QLineEdit { background: rgba(255, 254, 250, 240); border: 1px solid #aec2b8; border-radius: 7px; padding: 6px 10px 6px 9px; }
QLineEdit:hover { border-color: #9cb5aa; }
QLineEdit:focus { background: #fffefb; border-color: #6d9289; }
QPushButton#saveButton { background: rgba(36, 72, 76, 142); color: #f8ebcb; border: 1px solid rgba(202, 178, 119, 124);
                         border-radius: 5px; padding: 5px 12px; font-size: 12.5px; }
QPushButton#saveButton:hover { background: rgba(54, 98, 102, 205); border-color: #ebd59c; }
QPushButton#bandLink { background: rgba(255, 253, 247, 155); color: #2b545b; border: 1px solid rgba(168, 184, 174, 130);
                       border-radius: 5px; padding: 2px 8px; font-size: 12.5px; }
QPushButton#bandLink:hover, QPushButton#bandLink:focus { background: rgba(232, 241, 237, 220); border-color: #9ab3aa; }
QPushButton#bandLink:disabled { color: #95a4a0; background: transparent; border-color: transparent; }
QPushButton#link { color: #245e6a; background: transparent; border: 1px solid transparent;
                    border-radius: 4px; text-align: left; padding: 2px 5px; }
QPushButton#link:hover { background: rgba(232, 241, 237, 185); }
QPushButton#link:focus { border-color: #6b9a9d; }
QPushButton#link:disabled { color: #8c9995; }
QPushButton#subtleLink { color: #546f75; background: transparent; border: 1px solid transparent;
                         border-radius: 4px; padding: 2px 5px; font-size: 12.5px; }
QPushButton#subtleLink:hover { color: #234d55; background: rgba(229, 234, 223, 185); }
QPushButton#subtleLink:disabled { color: #9aa5a1; }
QTableView, QListWidget { background: transparent; border: none; alternate-background-color: rgba(236, 245, 241, 95); outline: 0; }
QTableView::item, QListWidget::item { padding: 3px 6px; border: none; }
QTableView::item:selected { background: transparent; color: #163b42; }
QTableView::item:focus { outline: none; border: none; }
QTableView::item:hover:!selected { background: rgba(226, 239, 228, 165); }
QHeaderView { background: transparent; border: none; }
QScrollArea, QWidget#roleSheet, QWidget#teamSheet { background: transparent; border: none; }
QTextBrowser { background: transparent; border: none; padding: 0; }
QScrollBar:vertical { background: rgba(116, 148, 138, 16); width: 6px; margin: 3px 1px 3px 1px; border-radius: 3px; }
QScrollBar::handle:vertical { background: rgba(107, 139, 129, 128); min-height: 28px; border-radius: 2.5px; }
QScrollBar::handle:vertical:hover { background: rgba(82, 118, 108, 200); }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QToolTip { color: #29373a; background: #fffaf0; border: 1px solid #b59b67; padding: 7px; }
"""

# 24x24 unified stroke-weight wuxia vector SVG icons ({c} = primary stroke, {a} = accent).
SVG_ICONS = {
    "life": (
        '<path d="M12 19.6 C12 19.6 4.2 14.3 4.2 9.1 A4.2 4.2 0 0 1 12 6.7 '
        'A4.2 4.2 0 0 1 19.8 9.1 C19.8 14.3 12 19.6 12 19.6 Z" '
        'fill="{c}" fill-opacity="0.10" stroke="{c}" stroke-width="1.65" stroke-linejoin="round"/>'
        '<path d="M7.3 9.2 A2.1 2.1 0 0 1 9.4 7.3" stroke="{a}" stroke-width="1.2" stroke-linecap="round" fill="none"/>'
    ),
    "qi": (
        '<circle cx="12" cy="12" r="8.2" fill="none" stroke="{c}" stroke-width="1.6"/>'
        '<path d="M12 3.8 A8.2 8.2 0 0 1 12 20.2 A4.1 4.1 0 0 1 12 12 A4.1 4.1 0 0 0 12 3.8 Z" '
        'fill="{c}" fill-opacity="0.18" stroke="{c}" stroke-width="1.4"/>'
        '<circle cx="12" cy="7.9" r="1.25" fill="{c}"/>'
        '<circle cx="12" cy="16.1" r="1.25" fill="none" stroke="{c}" stroke-width="1.3"/>'
    ),
    "sword": (
        '<path d="M18.8 5.2 L17.3 9.4 L9.2 17.5 L6.5 14.8 L14.6 6.7 Z" '
        'fill="{c}" fill-opacity="0.08" stroke="{c}" stroke-width="1.55" stroke-linejoin="round"/>'
        '<path d="M16.5 7.5 L10.2 13.8" stroke="{a}" stroke-width="1.15" stroke-linecap="round"/>'
        '<path d="M5.6 13.4 L10.6 18.4 M7.6 16.4 L4.7 19.3" stroke="{c}" stroke-width="1.65" stroke-linecap="round"/>'
        '<circle cx="4.3" cy="19.7" r="1.0" fill="{a}"/>'
    ),
    "yujian": (
        '<path d="M12 3.3 L14.1 6.4 L13.8 15.2 H10.2 L9.9 6.4 Z" '
        'fill="{c}" fill-opacity="0.08" stroke="{c}" stroke-width="1.5" stroke-linejoin="round"/>'
        '<path d="M12 5.4 V14.6" stroke="{a}" stroke-width="1.1" stroke-linecap="round"/>'
        '<path d="M7.6 15.3 Q12 16.7 16.4 15.3 M12 15.7 V19.6" stroke="{c}" stroke-width="1.6" stroke-linecap="round" fill="none"/>'
        '<circle cx="12" cy="20.4" r="1.05" fill="{a}"/>'
        '<path d="M6.2 11.2 Q4.8 8.4 6.7 5.8 M17.8 11.2 Q19.2 8.4 17.3 5.8" '
        'stroke="{a}" stroke-width="1.1" stroke-linecap="round" fill="none"/>'
    ),
    "shield": (
        '<path d="M12 3.4 L18.8 5.9 V11.4 C18.8 15.9 15.8 19.1 12 20.6 C8.2 19.1 5.2 15.9 5.2 11.4 V5.9 Z" '
        'fill="{c}" fill-opacity="0.09" stroke="{c}" stroke-width="1.6" stroke-linejoin="round"/>'
        '<path d="M12 6.4 V17.2 M8.4 10.6 H15.6" stroke="{a}" stroke-width="1.2" stroke-linecap="round"/>'
    ),
    "feather": (
        '<path d="M5.2 18.8 C6.4 11.4 11.4 6.2 19.2 4.6 C18.2 11.6 13.8 16.3 7.5 17.3" '
        'fill="{c}" fill-opacity="0.09" stroke="{c}" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M4.6 19.4 C8.8 15.2 13.1 10.8 18.8 5.1" stroke="{c}" stroke-width="1.45" stroke-linecap="round" fill="none"/>'
        '<path d="M9.6 13.8 L12.4 15.2 M12.6 10.7 L15.8 11.7" stroke="{a}" stroke-width="1.15" stroke-linecap="round"/>'
    ),
    "manual": (
        '<rect x="5.4" y="4" width="13.2" height="16" rx="1.6" fill="{c}" fill-opacity="0.08" stroke="{c}" stroke-width="1.55"/>'
        '<path d="M8.6 4.2 V19.8" stroke="{c}" stroke-width="1.35"/>'
        '<path d="M5.6 7.5 H8.5 M5.6 11.9 H8.5 M5.6 16.3 H8.5" stroke="{a}" stroke-width="1.2"/>'
        '<rect x="12.6" y="6.6" width="3.5" height="8.2" rx="0.6" fill="none" stroke="{a}" stroke-width="1.2"/>'
    ),
    "fist": (
        '<path d="M7.2 13.2 V9.4 A1.4 1.4 0 0 1 10 9.4 V11.2 '
        'M10 9.0 A1.4 1.4 0 0 1 12.8 9.0 V11.2 '
        'M12.8 9.2 A1.4 1.4 0 0 1 15.6 9.2 V11.4 '
        'M15.6 10.0 A1.3 1.3 0 0 1 18.2 10.0 V14.0 '
        'C18.2 17.0 16.1 19.4 12.7 19.4 H10.4 C8.0 19.4 6.5 17.6 6.5 15.2 V13.2 Z" '
        'fill="{c}" fill-opacity="0.09" stroke="{c}" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M7.0 13.6 H12.4 A1.4 1.4 0 0 1 12.4 16.3 H9.4" stroke="{a}" stroke-width="1.25" stroke-linecap="round" fill="none"/>'
    ),
    "crossed_swords": (
        '<path d="M5.6 18.4 L17.8 6.2 M17.8 6.2 L14.8 6.6 M17.8 6.2 L17.4 9.2" '
        'stroke="{c}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
        '<path d="M18.4 18.4 L6.2 6.2 M6.2 6.2 L9.2 6.6 M6.2 6.2 L6.6 9.2" '
        'stroke="{c}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
        '<path d="M6.4 14.5 L9.5 17.6 M17.6 14.5 L14.5 17.6" stroke="{a}" stroke-width="1.45" stroke-linecap="round"/>'
    ),
    "finger_kick": (
        '<path d="M5.5 17.5 L11.4 12.2 L18.8 7.5 L17.4 5.8 L10.2 10.4 L6.6 14.8" '
        'fill="{c}" fill-opacity="0.09" stroke="{c}" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M18.8 7.5 Q20.4 8.3 19.3 9.7 L16.9 10.5" stroke="{c}" stroke-width="1.45" stroke-linecap="round" fill="none"/>'
        '<path d="M4.8 11.4 Q8.4 7.6 13.6 5.6 M5.5 19.2 Q11.4 17.8 16.8 13.8" '
        'stroke="{a}" stroke-width="1.15" stroke-linecap="round" fill="none"/>'
    ),
    "poison_vial": (
        '<path d="M9.8 4.4 H14.2 M10.6 4.4 V7.4 L7.2 10.8 A5.4 5.4 0 1 0 16.8 10.8 L13.4 7.4 V4.4" '
        'fill="{c}" fill-opacity="0.09" stroke="{c}" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M7.6 14.6 Q10 13.5 12 14.6 T16.4 14.6" stroke="{a}" stroke-width="1.25" stroke-linecap="round" fill="none"/>'
        '<circle cx="11.2" cy="17.1" r="0.9" fill="{a}"/>'
    ),
    "gourd": (
        '<path d="M11.1 3.8 H12.9 V5.6 C14.9 6.0 15.8 7.8 15.1 9.5 C14.7 10.4 14.0 10.9 13.6 11.3 '
        'C16.0 12.3 17.3 14.6 16.7 17.0 C16.2 19.1 14.3 20.4 12 20.4 C9.7 20.4 7.8 19.1 7.3 17.0 '
        'C6.7 14.6 8.0 12.3 10.4 11.3 C10.0 10.9 9.3 10.4 8.9 9.5 C8.2 7.8 9.1 6.0 11.1 5.6 Z" '
        'fill="{c}" fill-opacity="0.09" stroke="{c}" stroke-width="1.55" stroke-linejoin="round"/>'
        '<path d="M10.1 11.2 H13.9 M12 14.1 V17.3 M10.4 15.7 H13.6" stroke="{a}" stroke-width="1.25" stroke-linecap="round"/>'
    ),
    "horse": (
        '<path d="M8.6 19.5 L9.1 14.8 L6.2 13.6 C5.1 13.1 4.8 11.7 5.7 10.7 L9.8 6.8 L11.1 4.4 '
        'L12.7 6.0 L14.5 4.8 L14.4 7.3 C17.1 9.0 18.2 12.7 17.6 19.5" '
        'fill="{c}" fill-opacity="0.09" stroke="{c}" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M14.6 8.6 C16.1 10.8 16.5 13.5 16.1 16.5" stroke="{a}" stroke-width="1.15" stroke-linecap="round" fill="none"/>'
        '<circle cx="10.2" cy="9.2" r="0.9" fill="{c}"/>'
    ),
    "armor": (
        '<path d="M8.2 4.8 L10.3 4.2 Q12 6.0 13.7 4.2 L15.8 4.8 L19.2 8.1 L16.7 10.8 L16.1 19.4 H7.9 L7.3 10.8 L4.8 8.1 Z" '
        'fill="{c}" fill-opacity="0.09" stroke="{c}" stroke-width="1.55" stroke-linejoin="round"/>'
        '<path d="M9.6 9.6 L12 11.5 L14.4 9.6 M9.3 14.2 H14.7 M12 11.5 V18.8" '
        'stroke="{a}" stroke-width="1.15" stroke-linecap="round" fill="none"/>'
    ),
    "seal": (
        '<rect x="5.2" y="5.2" width="13.6" height="13.6" rx="2.1" fill="{c}" fill-opacity="0.09" stroke="{c}" stroke-width="1.55"/>'
        '<path d="M8.4 9.0 H15.6 M12 9.0 V15.4 M8.8 12.2 H15.2 M9.0 15.4 H15.0" '
        'stroke="{a}" stroke-width="1.25" stroke-linecap="round"/>'
    ),
    "jade": (
        '<circle cx="12" cy="11.6" r="7.2" fill="{c}" fill-opacity="0.09" stroke="{c}" stroke-width="1.55"/>'
        '<circle cx="12" cy="11.6" r="2.4" fill="none" stroke="{c}" stroke-width="1.4"/>'
        '<path d="M9.8 5.5 Q12 3.2 14.2 5.5" stroke="{a}" stroke-width="1.2" stroke-linecap="round" fill="none"/>'
        '<path d="M12 18.8 V20.9 M10.7 19.9 H13.3" stroke="{a}" stroke-width="1.2" stroke-linecap="round"/>'
    ),
    "scroll": (
        '<path d="M6.4 5.5 H18.2 A1.8 1.8 0 0 1 20 7.3 V9.0 H17.5 V16.8 A2.1 2.1 0 0 1 15.4 18.9 H5.8 A1.8 1.8 0 0 1 4 17.1 V15.2 H6.4 Z" '
        'fill="{c}" fill-opacity="0.08" stroke="{c}" stroke-width="1.5" stroke-linejoin="round"/>'
        '<path d="M9.2 9.4 H14.8 M9.2 12.5 H14.8 M9.2 15.5 H13.0" stroke="{a}" stroke-width="1.2" stroke-linecap="round"/>'
    ),
    "roster": (
        '<circle cx="9.2" cy="8.2" r="3.1" fill="{c}" fill-opacity="0.09" stroke="{c}" stroke-width="1.55"/>'
        '<path d="M4.2 18.4 C4.2 14.3 14.2 14.3 14.2 18.4" fill="none" stroke="{c}" stroke-width="1.55" stroke-linecap="round"/>'
        '<circle cx="16.2" cy="9.2" r="2.4" fill="none" stroke="{a}" stroke-width="1.45"/>'
        '<path d="M14.8 17.8 C15.2 14.8 19.8 14.8 19.8 17.8" fill="none" stroke="{a}" stroke-width="1.45" stroke-linecap="round"/>'
    ),
    "search": (
        '<circle cx="10.4" cy="10.4" r="6.0" fill="{c}" fill-opacity="0.07" stroke="{c}" stroke-width="1.7"/>'
        '<path d="M15.0 15.0 L20.2 20.2" stroke="{c}" stroke-width="1.9" stroke-linecap="round"/>'
        '<path d="M7.7 10.0 A3.3 3.3 0 0 1 10.5 7.4" stroke="{a}" stroke-width="1.1" stroke-linecap="round" fill="none"/>'
    ),
    "detail": (
        '<rect x="5.4" y="4.2" width="13.2" height="15.6" rx="2.0" fill="{c}" fill-opacity="0.08" stroke="{c}" stroke-width="1.55"/>'
        '<circle cx="10.2" cy="9.2" r="1.8" fill="none" stroke="{a}" stroke-width="1.25"/>'
        '<path d="M7.9 13.2 H16.1 M7.9 16.0 H14.2" stroke="{a}" stroke-width="1.25" stroke-linecap="round"/>'
    ),
    "left_flag": (
        '<path d="M6.8 4.4 V19.8 M6.8 5.4 C10.6 4.0 13.6 7.4 18.0 5.6 L16.8 12.2 C13.0 13.8 10.2 10.6 6.8 12.0" '
        'fill="{c}" fill-opacity="0.12" stroke="{c}" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "right_flag": (
        '<path d="M17.2 4.4 V19.8 M17.2 5.4 C13.4 4.0 10.4 7.4 6.0 5.6 L7.2 12.2 C11.0 13.8 13.8 10.6 17.2 12.0" '
        'fill="{c}" fill-opacity="0.12" stroke="{c}" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "plus": (
        '<circle cx="12" cy="12" r="7.8" fill="none" stroke="{c}" stroke-width="1.5"/>'
        '<path d="M8.5 12 H15.5 M12 8.5 V15.5" stroke="{c}" stroke-width="1.6" stroke-linecap="round"/>'
    ),
    "clear": (
        '<circle cx="12" cy="12" r="7.8" fill="none" stroke="{c}" stroke-width="1.45"/>'
        '<path d="M9.3 9.3 L14.7 14.7 M14.7 9.3 L9.3 14.7" stroke="{c}" stroke-width="1.55" stroke-linecap="round"/>'
    ),
    "remove": (
        '<circle cx="12" cy="12" r="7.8" fill="none" stroke="{c}" stroke-width="1.45"/>'
        '<path d="M8.5 12 H15.5" stroke="{c}" stroke-width="1.6" stroke-linecap="round"/>'
    ),
    "crown": (
        '<path d="M4.8 16.5 L6.2 8.2 L9.8 11.4 L12 6.2 L14.2 11.4 L17.8 8.2 L19.2 16.5 Z" '
        'fill="{c}" fill-opacity="0.10" stroke="{c}" stroke-width="1.55" stroke-linejoin="round"/>'
        '<path d="M5.6 19.0 H18.4" stroke="{a}" stroke-width="1.4" stroke-linecap="round"/>'
    ),
    "exchange": (
        '<path d="M4.8 8.6 H18.6 L15.8 5.8 M19.2 15.4 H5.4 L8.2 18.2" '
        'stroke="{c}" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
    ),
    "copy": (
        '<rect x="8.6" y="4.8" width="10.2" height="11.8" rx="1.5" fill="none" stroke="{a}" stroke-width="1.4"/>'
        '<rect x="5.2" y="7.6" width="10.2" height="11.8" rx="1.5" fill="{c}" fill-opacity="0.06" stroke="{c}" stroke-width="1.5"/>'
    ),
}

def gradient(rect, start, end):
    paint = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    paint.setColorAt(0, QColor(start))
    paint.setColorAt(1, QColor(end))
    return paint


def paper_color(top, bottom, position, opacity):
    first, last = QColor(top), QColor(bottom)
    return QColor.fromRgbF(
        first.redF() * (1 - position) + last.redF() * position,
        first.greenF() * (1 - position) + last.greenF() * position,
        first.blueF() * (1 - position) + last.blueF() * position,
        opacity,
    )


ICON_FOR_TEXT = {
    "人物库": "roster",
    "人物详情": "detail",
    "论武列阵": "crossed_swords",
    "左阵": "left_flag",
    "右阵": "right_flag",
    "称号与功法": "seal",
    "装备套装": "armor",
    "其他属性": "jade",
    "装备": "sword",
    "生命": "life",
    "内力": "qi",
    "攻击": "sword",
    "防御": "shield",
    "轻功": "feather",
    "武常": "manual",
    "拳掌": "fist",
    "御剑": "yujian",
    "兵器": "crossed_swords",
    "指腿": "finger_kick",
    "暗毒": "poison_vial",
    "医疗": "gourd",
    "武器": "sword",
    "防具": "armor",
    "坐骑": "horse",
    "邀为援手": "plus",
    "立为核心": "crown",
    "互换两阵": "exchange",
    "清除": "clear",
    "撤下选中": "remove",
    "复制序号": "copy",
    "换阵": "exchange",
    "展开详情": "detail",
    "收起详情": "detail",
    "存档": "scroll",
    "保存": "scroll",
}
_ICON_KEYWORDS = tuple(sorted(ICON_FOR_TEXT.items(), key=lambda pair: len(pair[0]), reverse=True))


def icon_for_text(text):
    if not text:
        return None
    if text in ICON_FOR_TEXT:
        return ICON_FOR_TEXT[text]
    for caption, icon in _ICON_KEYWORDS:
        if caption in text:
            return icon
    return None


@lru_cache(maxsize=256)
def _svg_renderer(kind, color, accent):
    body = SVG_ICONS.get(kind)
    if not body:
        return None
    document = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
        f'{body.format(c=color, a=accent)}'
        '</svg>'
    )
    return QSvgRenderer(QByteArray(document.encode("utf-8")))


def draw_icon(painter, kind, rect, color="#8f7848", accent="#caa96b"):
    """Draw one semantic, unified-stroke wuxia SVG icon inside the supplied rectangle."""
    if not kind or rect.isEmpty():
        return
    renderer = _svg_renderer(kind, QColor(color).name(), QColor(accent).name())
    if renderer is None or not renderer.isValid():
        return
    side = min(rect.width(), rect.height())
    target = QRectF(rect.center().x() - side / 2, rect.center().y() - side / 2, side, side)
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter, target)
    painter.restore()


def icon_pixmap(kind, size=20, color="#6d8a84", accent="#b99c62"):
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    draw_icon(painter, kind, QRectF(1, 1, size - 2, size - 2), color, accent)
    painter.end()
    return pixmap


class IconMark(QWidget):
    def __init__(self, kind, color="#8d7547", accent=None, size=18, parent=None):
        super().__init__(parent)
        self.kind = kind
        self.color = color
        self.accent = accent or color
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, _event):
        if not self.kind:
            return
        painter = QPainter(self)
        draw_icon(painter, self.kind, QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5),
                  self.color, self.accent)


class InkNameLabel(QLabel):
    """Calligraphy name sitting on a faint wet-ink bloom; no brush line competing with it."""

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        text = self.text()
        if text:
            metrics = painter.fontMetrics()
            advance = metrics.horizontalAdvance(text)
            rect = QRectF(self.rect())
            baseline = rect.center().y() + (metrics.ascent() - metrics.descent()) / 2
            bloom = QRadialGradient(
                QPointF(rect.left() + min(advance, 90.0) * 0.34, baseline - metrics.ascent() * 0.44),
                max(30.0, advance * 0.70),
            )
            bloom.setColorAt(0.0, QColor(44, 76, 78, 11))
            bloom.setColorAt(0.50, QColor(44, 76, 78, 5))
            bloom.setColorAt(1.0, QColor(44, 76, 78, 0))
            painter.fillRect(rect, bloom)
        painter.end()
        super().paintEvent(event)


class SealMark(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(23, 31)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect, 3, 3)
        painter.fillPath(path, QColor("#2f6560"))
        painter.setPen(QPen(QColor("#dfc080"), 0.85))
        painter.drawRoundedRect(rect.adjusted(2, 2, -2, -2), 1.8, 1.8)
        painter.setPen(QColor("#f7ecd4"))
        font = painter.font()
        font.setPixelSize(11)
        font.setWeight(font.Weight.DemiBold)
        painter.setFont(font)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "群\n战")


def picture(painter, pixmap, target, source):
    if pixmap.isNull() or target.isEmpty():
        return
    aspect = target.width() / target.height()
    if source.width() > source.height() * aspect:
        width = source.height() * aspect
        source = QRectF(source.center().x() - width / 2, source.y(), width, source.height())
    else:
        height = source.width() / aspect
        source = QRectF(source.x(), source.center().y() - height / 2, source.width(), height)
    painter.drawPixmap(target, pixmap, source)


class ScenicCanvas(QWidget):
    def __init__(self, landscape):
        super().__init__()
        self.landscape = landscape

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        rect = QRectF(self.rect())
        painter.fillRect(rect, QColor("#24454a"))
        picture(painter, self.landscape, rect, QRectF(self.landscape.rect()))
        if not self.landscape.isNull():
            # Keep the pavilion and moon visible above the cards while softly muting contrast.
            top = QRectF(0, 0, rect.width(), min(106, rect.height()))
            source = QRectF(0, 0, self.landscape.width(), self.landscape.height() * 0.27)
            picture(painter, self.landscape, top, source)
            shade = QLinearGradient(top.topLeft(), top.topRight())
            shade.setColorAt(0, QColor(14, 38, 42, 138))
            shade.setColorAt(0.42, QColor(14, 38, 42, 78))
            shade.setColorAt(0.72, QColor(14, 38, 42, 26))
            shade.setColorAt(1, QColor(14, 38, 42, 96))
            painter.fillRect(top, shade)
            veil = QLinearGradient(QPointF(0, rect.top()), QPointF(0, rect.bottom()))
            veil.setColorAt(0, QColor(246, 244, 234, 8))
            veil.setColorAt(0.22, QColor(246, 244, 234, 28))
            veil.setColorAt(0.62, QColor(246, 244, 234, 68))
            veil.setColorAt(0.94, QColor(235, 240, 231, 22))
            veil.setColorAt(1, QColor(235, 240, 231, 8))
            painter.fillRect(rect, veil)
            # Gentle vignette: deepens the outer margins so the paper panels lift off the scenery.
            vignette = QRadialGradient(rect.center(), max(rect.width(), rect.height()) * 0.74)
            vignette.setColorAt(0.50, QColor(12, 34, 38, 0))
            vignette.setColorAt(0.80, QColor(12, 34, 38, 22))
            vignette.setColorAt(1.0, QColor(12, 34, 38, 52))
            painter.fillRect(rect, vignette)
            foot = QRectF(0, rect.height() - 96, rect.width(), 96)
            painter.fillRect(foot, gradient(foot, "#00224347", "#961b3c41"))


class PaperCard(QFrame):
    def __init__(self, landscape, tone="jade", ornament=True):
        super().__init__()
        self.landscape = landscape
        self.tone = tone
        self.ornament = ornament

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        rect = QRectF(self.rect()).adjusted(2, 1, -2, -3)
        top, bottom, border, rim = PAPER[self.tone]
        path = QPainterPath()
        path.addRoundedRect(rect, 11, 11)

        # Layered ambient shadow: a wide soft halo plus a tighter contact shadow.
        painter.fillPath(path.translated(0, 4.5), QColor(16, 38, 40, 20))
        painter.fillPath(path.translated(0, 2.2), QColor(16, 38, 40, 26))
        painter.fillPath(path.translated(0, 0.8), QColor(16, 38, 40, 34))
        painter.fillPath(path, gradient(rect, top, bottom))

        if not self.landscape.isNull():
            painter.save()
            painter.setClipPath(path)
            painter.setOpacity(0.045 if self.tone == "jade" else 0.038)
            backdrop = QRectF(rect.left(), rect.top() + rect.height() * 0.46, rect.width(), rect.height() * 0.54)
            source = QRectF(0, self.landscape.height() * 0.62, self.landscape.width(), self.landscape.height() * 0.38)
            picture(painter, self.landscape, backdrop, source)
            painter.setOpacity(1)
            fade = QLinearGradient(backdrop.topLeft(), backdrop.bottomLeft())
            fade.setColorAt(0, paper_color(top, bottom, 0.46, 1.0))
            fade.setColorAt(0.30, paper_color(top, bottom, 0.62, 0.72))
            fade.setColorAt(1, paper_color(top, bottom, 1.0, 0.0))
            painter.fillRect(backdrop, fade)
            # Bottom weight: a faint inner shade so the sheet reads as a solid slab.
            inner_shade = QLinearGradient(rect.bottomLeft() - QPointF(0, 26), rect.bottomLeft())
            inner_shade.setColorAt(0, QColor(26, 58, 54, 0))
            inner_shade.setColorAt(1, QColor(26, 58, 54, 20))
            painter.fillRect(QRectF(rect.left(), rect.bottom() - 26, rect.width(), 26), inner_shade)
            # Matching bevel under the top rim: thickness without another border line.
            top_shade = QLinearGradient(rect.topLeft(), rect.topLeft() + QPointF(0, 13))
            top_shade.setColorAt(0, QColor(24, 54, 50, 12))
            top_shade.setColorAt(1, QColor(24, 54, 50, 0))
            painter.fillRect(QRectF(rect.left(), rect.top(), rect.width(), 13), top_shade)
            painter.restore()

        # Jade edge: crisp cream highlight along the top edge, softer light down the sides.
        inner_rect = rect.adjusted(1.1, 1.1, -1.1, -1.1)
        sheen = QLinearGradient(inner_rect.topLeft(), inner_rect.topRight())
        sheen.setColorAt(0.0, QColor(255, 255, 250, 30))
        sheen.setColorAt(0.16, QColor(255, 255, 250, 148))
        sheen.setColorAt(0.62, QColor(255, 255, 250, 96))
        sheen.setColorAt(1.0, QColor(255, 255, 250, 40))
        painter.setPen(QPen(sheen, 1.0))
        painter.drawLine(QPointF(inner_rect.left() + 12, inner_rect.top()),
                         QPointF(inner_rect.right() - 12, inner_rect.top()))

        # Short corner light down the upper sides only; the long edges stay quiet.
        side_len = max(18.0, inner_rect.height() * 0.26)
        side = QLinearGradient(QPointF(inner_rect.left(), inner_rect.top()),
                               QPointF(inner_rect.left(), inner_rect.top() + side_len))
        side.setColorAt(0.0, QColor(255, 255, 250, 105))
        side.setColorAt(0.55, QColor(255, 255, 250, 26))
        side.setColorAt(1.0, QColor(255, 255, 250, 0))
        painter.setPen(QPen(side, 0.9))
        painter.drawLine(QPointF(inner_rect.left(), inner_rect.top() + 12),
                         QPointF(inner_rect.left(), inner_rect.top() + 12 + side_len))
        painter.drawLine(QPointF(inner_rect.right(), inner_rect.top() + 12),
                         QPointF(inner_rect.right(), inner_rect.top() + 12 + side_len))

        border_color = QColor(border)
        border_color.setAlpha(148)
        painter.setPen(QPen(border_color, 0.8))
        painter.drawPath(path)

        if self.ornament:
            # A single quiet corner flourish at the foot; the top-left is occupied by the title plate.
            self.draw_corner(painter, rect.right() - 7, rect.bottom() - 7, -1, -1)

    @staticmethod
    def draw_corner(painter, x, y, horizontal, vertical):
        painter.save()
        painter.translate(x, y)
        painter.scale(horizontal, vertical)
        accent = QPainterPath(QPointF(0, 20))
        accent.cubicTo(0, 6.5, 3.8, 1, 13, 1)
        accent.cubicTo(18.5, 1, 20.5, 4.2, 27, 2.2)
        painter.setPen(QPen(QColor(172, 142, 84, 70), 0.75, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawPath(accent)
        curl = QPainterPath(QPointF(5.2, 12))
        curl.cubicTo(2.4, 7.8, 8.4, 5.8, 10.8, 9.2)
        painter.setPen(QPen(QColor(172, 142, 84, 52), 0.65, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawPath(curl)
        painter.restore()


def _soften(color, toward, amount):
    base, target = QColor(color), QColor(toward)
    return QColor.fromRgbF(
        base.redF() * (1 - amount) + target.redF() * amount,
        base.greenF() * (1 - amount) + target.greenF() * amount,
        base.blueF() * (1 - amount) + target.blueF() * amount,
    ).name()


class TitleBand(QFrame):
    """Full-width lacquer bar that caps each column with one consistent heading language."""

    def __init__(self, tone="jade", emblem=None, variant="main"):
        super().__init__()
        self.tone = tone
        self.emblem = emblem
        self.variant = variant
        self.setMinimumHeight(32 if variant == "sub" else 36)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1.5, 1, -1.5, -2)
        if rect.width() <= 24:
            return
        colors = BANDS[self.tone]
        if self.variant == "sub":
            # Nested team bars sit one step lighter than the column bar above them.
            colors = tuple(_soften(color, "#f2f7f3", 0.10) for color in colors)
        path = QPainterPath()
        path.addRoundedRect(rect, 7 if self.variant == "sub" else 8, 7 if self.variant == "sub" else 8)

        fill = QLinearGradient(QPointF(rect.left(), rect.top()), QPointF(rect.right(), rect.bottom()))
        for position, color in zip((0.0, 0.55, 1.0), colors):
            fill.setColorAt(position, QColor(color))

        painter.fillPath(path.translated(0, 1.2), QColor(15, 34, 37, 34))
        painter.fillPath(path, fill)

        # Sheen across the bar so it reads as a polished lacquer strip, not a flat block.
        sheen = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        sheen.setColorAt(0.0, QColor(255, 245, 214, 34))
        sheen.setColorAt(0.45, QColor(255, 245, 214, 8))
        sheen.setColorAt(1.0, QColor(8, 26, 30, 22))
        painter.save()
        painter.setClipPath(path)
        painter.fillRect(rect, sheen)
        painter.restore()

        rim_color = QColor("#d9c28a" if self.variant == "main" else "#cfb888")
        painter.setPen(QPen(rim_color, 0.85))
        painter.drawPath(path)

        painter.setPen(QPen(QColor(250, 238, 200, 62), 0.7))
        painter.drawLine(
            QPointF(rect.left() + 13, rect.top() + 2.0),
            QPointF(rect.right() - 13, rect.top() + 2.0),
        )

        medallion_r = 9.6 if self.variant == "sub" else 11.0
        mid_y = rect.center().y()
        emblem_center = QPointF(rect.left() + 15.0, mid_y)
        painter.setPen(QPen(QColor(232, 212, 164, 168), 0.85))
        painter.setBrush(QColor(12, 34, 38, 58))
        painter.drawEllipse(emblem_center, medallion_r, medallion_r)
        if self.variant == "main":
            painter.setPen(QPen(QColor("#e7d19b"), 0.9))
            painter.drawEllipse(emblem_center, medallion_r - 2.0, medallion_r - 2.0)
        icon_size = 12.5 if self.variant == "sub" else 14.5
        draw_icon(
            painter,
            self.emblem,
            QRectF(emblem_center.x() - icon_size / 2, emblem_center.y() - icon_size / 2, icon_size, icon_size),
            "#f5e9c6",
            "#d9be7f",
        )



class TopScroll(QWidget):
    """Mist band and a short cloud flourish that carry the masthead toward the save dock."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setMinimumHeight(26)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        width, height = self.width(), self.height()
        if width < 50:
            return
        mid = height * 0.54
        fog = QLinearGradient(QPointF(0, mid - 16), QPointF(0, mid + 16))
        fog.setColorAt(0.0, QColor(238, 241, 226, 0))
        fog.setColorAt(0.5, QColor(238, 241, 226, 25))
        fog.setColorAt(1.0, QColor(238, 241, 226, 0))
        painter.fillRect(QRectF(0, mid - 16, width, 32), fog)

        flourish = min(250.0, width * 0.46)
        thread = QLinearGradient(QPointF(2, mid), QPointF(flourish, mid))
        thread.setColorAt(0.0, QColor(206, 184, 139, 62))
        thread.setColorAt(0.45, QColor(206, 184, 139, 42))
        thread.setColorAt(1.0, QColor(206, 184, 139, 0))
        painter.setPen(QPen(thread, 0.8))
        painter.drawLine(QPointF(2, mid), QPointF(flourish, mid))

        cx = 26.0
        curl = QPainterPath(QPointF(cx, mid + 1.2))
        curl.cubicTo(cx + 5, mid + 1.2, cx + 7, mid - 3.2, cx + 11.5, mid - 2.6)
        curl.cubicTo(cx + 15, mid - 2.1, cx + 13.6, mid + 1.8, cx + 10.2, mid + 1.5)
        painter.setPen(QPen(QColor(206, 184, 139, 40), 0.75, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawPath(curl)

        ridge = QPainterPath(QPointF(0, mid + 8))
        ridge.cubicTo(flourish * 0.18, mid + 3, flourish * 0.30, mid - 1.5, flourish * 0.44, mid + 2.5)
        ridge.cubicTo(flourish * 0.58, mid + 5.5, flourish * 0.64, mid + 7, flourish * 0.72, mid + 6)
        painter.setPen(QPen(QColor(222, 231, 214, 26), 1.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawPath(ridge)


class ThreadLine(QWidget):
    """Section rule that leaves the heading like a thread, fading out instead of ending hard."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFixedHeight(12)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        width, mid = self.width(), self.height() / 2
        if width < 24:
            return
        thread = QLinearGradient(QPointF(0, mid), QPointF(width - 2, mid))
        thread.setColorAt(0.0, QColor(178, 150, 92, 0))
        thread.setColorAt(0.06, QColor(178, 150, 92, 78))
        thread.setColorAt(0.45, QColor(184, 158, 104, 46))
        thread.setColorAt(1.0, QColor(184, 158, 104, 0))
        painter.setPen(QPen(thread, 0.7))
        painter.drawLine(QPointF(0, mid), QPointF(width - 2, mid))


class JadeHeader(QHeaderView):
    def paintEvent(self, _event):
        painter = QPainter(self.viewport())
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.viewport().rect()).adjusted(0, 0, -1, -1)
        plaque = QPainterPath()
        plaque.addRoundedRect(rect, 5, 5)
        painter.fillPath(plaque, gradient(rect, "#36656a", "#21464b"))
        painter.setPen(QPen(QColor("#baa36e"), 0.85))
        painter.drawPath(plaque)
        painter.setPen(QPen(QColor(235, 224, 187, 72), 0.65))
        painter.drawLine(QPointF(rect.left() + 6, rect.bottom() - 2), QPointF(rect.right() - 6, rect.bottom() - 2))

        for logical in range(self.count()):
            x = self.sectionViewportPosition(logical)
            section = QRectF(x, rect.top(), self.sectionSize(logical), rect.height())
            if logical and section.left() > rect.left() + 3:
                painter.setPen(QPen(QColor(235, 224, 187, 48), 0.65))
                painter.drawLine(QPointF(section.left(), section.top() + 7), QPointF(section.left(), section.bottom() - 7))
            text = self.model().headerData(logical, self.orientation())
            font = self.font()
            font.setWeight(font.Weight.DemiBold)
            painter.setFont(font)
            painter.setPen(QColor("#fbf0d6"))
            is_sorted = self.isSortIndicatorShown() and self.sortIndicatorSection() == logical
            # Match column content alignment: 名称/称号 left-aligned, numeric columns right-aligned.
            if logical in (1, 2):
                text_rect = section.adjusted(10, 0, -14 if is_sorted else -8, -1)
                align = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
            else:
                text_rect = section.adjusted(4, 0, -16 if is_sorted else -10, -1)
                align = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            painter.drawText(text_rect, align, str(text or ""))
            if is_sorted:
                direction = -1 if self.sortIndicatorOrder() == Qt.SortOrder.AscendingOrder else 1
                cx, cy = section.right() - 8, section.center().y()
                arrow = QPolygonF([
                    QPointF(cx - 2.8, cy - direction * 2),
                    QPointF(cx + 2.8, cy - direction * 2),
                    QPointF(cx, cy + direction * 2),
                ])
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor("#f5dca2"))
                painter.drawPolygon(arrow)


class JadeButton(QPushButton):
    def __init__(self, text, icon=None, compact=False):
        super().__init__(text)
        self.icon = icon
        self.compact = compact
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def sizeHint(self):
        size = super().sizeHint()
        height = 30 if self.compact else 34
        size.setHeight(max(size.height(), height))
        if self.compact:
            metrics = self.fontMetrics()
            width = metrics.horizontalAdvance(self.text()) + (18 if self.icon else 0) + 24
            size.setWidth(min(size.width(), max(width, 64)))
        return size

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        inset = 1.0 if self.compact else 1.5
        rect = QRectF(self.rect()).adjusted(inset, inset, -inset, -inset - 1.0)
        radius = 6.0 if self.compact else 7.0
        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)
        option = QStyleOptionButton()
        self.initStyleOption(option)
        enabled = self.isEnabled()
        hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
        pressed = self.isDown()
        side = self.property("side")
        jade = ("#f7fbfb", "#e3eef0") if side else ("#fffef9", "#edf2ed")
        colors = (
            ("#e9ece7", "#d9ded8") if not enabled else
            ("#d9e9e2", "#c9dcd4") if pressed else
            ("#f7fcf9", "#e4f0ea") if hovered else jade
        )
        edge = "#bfa670" if hovered or pressed else ("#c8cbc2" if not enabled else "#aebdb7")
        ink = "#7a6342" if self.icon in ("crown", "plus") else "#467078"
        if not enabled:
            ink = "#939b93"

        # Soft contact shadow only; no heavy bevel block.
        painter.fillPath(path.translated(0, 0.9), QColor(28, 44, 40, 18 if enabled else 8))
        painter.fillPath(path, gradient(rect, *colors))

        glaze = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        glaze.setColorAt(0.0, QColor(255, 255, 252, 190 if enabled else 90))
        glaze.setColorAt(0.34, QColor(255, 255, 252, 30))
        glaze.setColorAt(1.0, QColor(255, 255, 255, 0))
        painter.save()
        painter.setClipPath(path)
        painter.fillRect(rect, glaze)
        painter.restore()

        painter.setPen(QPen(QColor(edge), 0.8))
        painter.drawPath(path)
        inner = rect.adjusted(1.25, 1.25, -1.25, -1.25)
        painter.setPen(QPen(QColor(255, 255, 252, 150), 0.7))
        painter.drawRoundedRect(inner, radius - 1.5, radius - 1.5)

        metrics = painter.fontMetrics()
        has_icon = bool(self.icon)
        icon_span = (16 if self.compact else 22) if has_icon else 0
        width = icon_span + metrics.horizontalAdvance(self.text())
        left = rect.center().x() - width / 2
        center = rect.center().y()
        if has_icon:
            side_px = 13.0 if self.compact else 17.0
            draw_icon(painter, self.icon,
                      QRectF(left, center - side_px / 2, side_px, side_px), ink, "#b79b60")
        painter.setPen(QColor("#29454a" if enabled else "#858d84"))
        painter.drawText(QPointF(left + icon_span, center + (metrics.ascent() - metrics.descent()) / 2), self.text())
        if self.hasFocus():
            painter.setPen(QPen(QColor("#5b8583"), 0.9, Qt.PenStyle.DashLine))
            painter.drawRoundedRect(rect.adjusted(3.2, 3.2, -3.2, -3.2), 4, 4)


class IconButton(QPushButton):
    """Small lacquered tile for secondary actions such as copy or clear."""

    def __init__(self, icon, tooltip, size=22, color="#57706f", parent=None):
        super().__init__(parent)
        self.icon = icon
        self.color = color
        self.setFixedSize(size, size)
        self.setToolTip(tooltip)
        self.setAccessibleName(tooltip)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.6, 0.6, -0.6, -0.6)
        path = QPainterPath()
        path.addRoundedRect(rect, 5, 5)
        option = QStyleOptionButton()
        self.initStyleOption(option)
        enabled = self.isEnabled()
        hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
        painter.fillPath(path, QColor(255, 253, 246, 205 if hovered else 130))
        painter.setPen(QPen(QColor(172, 150, 105, 145 if hovered else 90), 0.8))
        painter.drawPath(path)
        side = min(rect.width(), rect.height()) - 7
        draw_icon(painter, self.icon,
                  QRectF(rect.center().x() - side / 2, rect.center().y() - side / 2, side, side),
                  self.color if enabled else "#a3aaa2", "#b79b60")


# 品阶底色：1 白、2 绿、3 蓝、4 金、5 红（内功/轻功按技能记录第 18 字段）
# 品阶底色：白/绿/蓝/金/红，低饱和渐变 + 发丝级同色描边，避免荧光笔感
GRADE_TIERS = {
    1: ((255, 255, 252, 0), (255, 255, 252, 0), (120, 140, 132, 0), "#2f4a50"),
    2: ((96, 166, 124, 14), (96, 166, 124, 24), (96, 166, 124, 0), "#33564a"),
    3: ((84, 134, 190, 14), (84, 134, 190, 24), (84, 134, 190, 0), "#304c5f"),
    4: ((196, 160, 88, 16), (196, 160, 88, 26), (196, 160, 88, 0), "#5f4c2b"),
    5: ((184, 92, 84, 14), (184, 92, 84, 24), (184, 92, 84, 0), "#5f3733"),
}


def grade_tier_for_level(level):
    """武学 +1..+9 → 五档；内功/轻功 1..5 直接对档。"""
    if level >= 8:
        return 5
    if level >= 6:
        return 4
    if level >= 4:
        return 3
    if level >= 2:
        return 2
    return 1 if level >= 1 else 0


def grade_stylesheet(tier):
    top, bottom, edge, text = GRADE_TIERS[tier]
    return (
        f"color: {text};"
        f"background: qlineargradient(x1:0, y1:0, x2:0, y2:1,"
        f" stop:0 rgba({top[0]}, {top[1]}, {top[2]}, {top[3]}),"
        f" stop:1 rgba({bottom[0]}, {bottom[1]}, {bottom[2]}, {bottom[3]}));"
        f"border: 1px solid rgba({edge[0]}, {edge[1]}, {edge[2]}, {max(edge[3], 0)});"
        "border-radius: 3px; padding: 0px 5px;"
    )


class GradeLabel(QWidget):
    """Non-interactive twin of EffectButton: same tag geometry for the 专精 value."""

    def __init__(self, text, tier=0, parent=None):
        super().__init__(parent)
        self._text = text
        self._tier = max(0, min(5, int(tier)))
        font = self.font()
        font.setWeight(QFont.Weight.DemiBold)
        self.setFont(font)
        self.setFixedHeight(21)
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)

    def sizeHint(self):
        metrics = QFontMetrics(self.font())
        return QSize(metrics.horizontalAdvance(self._text) + 14, 21)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setFont(self.font())
        metrics = painter.fontMetrics()
        text_width = metrics.horizontalAdvance(self._text)
        if self._tier:
            top, bottom, _edge, _text_color = GRADE_TIERS[self._tier]
            box = QRectF(0.0, self.rect().center().y() - 8.0, text_width + 10.0, 16.5)
            fill = QLinearGradient(box.topLeft(), box.topRight())
            fill.setColorAt(0.0, QColor(top[0], top[1], top[2], 0))
            fill.setColorAt(0.14, QColor(*top))
            fill.setColorAt(0.62, QColor(*bottom))
            fill.setColorAt(1.0, QColor(bottom[0], bottom[1], bottom[2], 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(fill)
            painter.drawRoundedRect(box, 3.0, 3.0)
        color = QColor(GRADE_TIERS[self._tier][3]) if self._tier else QColor("#1e5b68")
        painter.setPen(color)
        baseline = self.rect().center().y() + (metrics.ascent() - metrics.descent()) / 2
        painter.drawText(QPointF(4.0, baseline), self._text)


class RealmLabel(QWidget):
    """境界 tag on the name baseline: 行楷 大字 + 小字, colours kept muted against the ink name."""

    MAJOR_COLOR = "#6f7a68"
    SUB_COLOR = "#8b948a"

    def __init__(self, major, sub, name_font, major_size, parent=None):
        super().__init__(parent)
        self.major = major
        self.sub = sub
        self.major_font = QFont(name_font)
        self.major_font.setPixelSize(major_size)
        self.sub_font = QFont(name_font)
        self.sub_font.setPixelSize(max(15, int(major_size * 0.52)))
        self.dot_font = QFont(name_font)
        self.dot_font.setPixelSize(max(12, int(major_size * 0.40)))
        self.base_font = QFont(name_font)
        self.base_font.setPixelSize(42)
        self.setFixedHeight(50)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def _pieces(self):
        major_w = QFontMetrics(self.major_font).horizontalAdvance(self.major)
        dot_w = QFontMetrics(self.dot_font).horizontalAdvance("·") + 6 if self.sub else 0
        sub_w = QFontMetrics(self.sub_font).horizontalAdvance(self.sub) if self.sub else 0
        return major_w, dot_w, sub_w

    def sizeHint(self):
        major_w, dot_w, sub_w = self._pieces()
        return QSize(int(major_w + dot_w + sub_w) + 2, 50)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        metrics = QFontMetrics(self.base_font)
        baseline = self.rect().center().y() + (metrics.ascent() - metrics.descent()) / 2
        major_w, dot_w, sub_w = self._pieces()
        x = 0.0
        painter.setFont(self.major_font)
        painter.setPen(QColor(self.MAJOR_COLOR))
        painter.drawText(QPointF(x, baseline), self.major)
        x += major_w
        if self.sub:
            painter.setFont(self.dot_font)
            painter.setPen(QColor(self.SUB_COLOR))
            painter.drawText(QPointF(x + 2, baseline), "·")
            x += dot_w
            painter.setFont(self.sub_font)
            painter.setPen(QColor(self.SUB_COLOR))
            painter.drawText(QPointF(x, baseline), self.sub)


class CountBadge(QWidget):
    """Engraved tally on a title bar: cream numerals, muted unit, hairline gold rim."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current = 0
        self.total = 6
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFixedHeight(21)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.number_font = QFont("Consolas")
        self.number_font.setPixelSize(12)
        self.number_font.setWeight(QFont.Weight.DemiBold)
        self.unit_font = QFont("Microsoft YaHei UI")
        self.unit_font.setPixelSize(10)

    def set_counts(self, current, total):
        if (current, total) != (self.current, self.total):
            self.current, self.total = current, total
            self.updateGeometry()
            self.update()

    def _label(self):
        return f"{self.current} / {self.total}"

    def sizeHint(self):
        number_width = QFontMetrics(self.number_font).horizontalAdvance(self._label())
        unit_width = QFontMetrics(self.unit_font).horizontalAdvance("人")
        return QSize(number_width + unit_width + 24, 21)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(rect, 6, 6)
        full = self.total > 0 and self.current >= self.total
        painter.fillPath(path, QColor(8, 30, 34, 100 if full else 76))
        painter.setPen(QPen(QColor(226, 200, 138, 176 if full else 104), 0.85))
        painter.drawPath(path)
        painter.setPen(QPen(QColor(255, 246, 214, 34), 0.7))
        painter.drawLine(QPointF(rect.left() + 6, rect.top() + 1.2),
                         QPointF(rect.right() - 6, rect.top() + 1.2))

        number_fm = QFontMetrics(self.number_font)
        unit_fm = QFontMetrics(self.unit_font)
        label = self._label()
        gap = 3
        total_width = number_fm.horizontalAdvance(label) + gap + unit_fm.horizontalAdvance("人")
        x = rect.center().x() - total_width / 2
        baseline = rect.center().y() + (number_fm.ascent() - number_fm.descent()) / 2
        painter.setFont(self.number_font)
        painter.setPen(QColor("#f8edd4" if full else "#ecdfc2"))
        painter.drawText(QPointF(x, baseline), label)
        painter.setFont(self.unit_font)
        painter.setPen(QColor(216, 205, 176, 160))
        painter.drawText(QPointF(x + number_fm.horizontalAdvance(label) + gap, baseline - 0.5), "人")


class EffectButton(QPushButton):
    """Skill or set name: no fill, ink-darkening text, a gold margin tick while active."""

    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setObjectName("effect")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFlat(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        font = self.font()
        font.setWeight(QFont.Weight.DemiBold)
        self.setFont(font)
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
        self._pinned = False
        self._grade = 0

    def set_pinned(self, pinned):
        if pinned != self._pinned:
            self._pinned = pinned
            self.update()

    def is_pinned(self):
        return self._pinned

    def set_grade(self, grade):
        grade = max(0, min(5, int(grade)))
        if grade != self._grade:
            self._grade = grade
            self.updateGeometry()
            self.update()

    def sizeHint(self):
        metrics = QFontMetrics(self.font())
        return QSize(metrics.horizontalAdvance(self.text()) + 17, 21)

    def enterEvent(self, event):
        super().enterEvent(event)
        self.update()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self.update()

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self.update()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        active = self._pinned or self.hasFocus()
        hovered = self.underMouse()
        painter.setFont(self.font())
        metrics = painter.fontMetrics()
        base_color = QColor(GRADE_TIERS[self._grade][3]) if self._grade else QColor("#1e5b68")
        color = QColor("#0b414b") if active else QColor("#14555f") if hovered else base_color
        if self._grade:
            top, bottom, edge, _ = GRADE_TIERS[self._grade]
            lift = 22 if (hovered or active) else 0
            box = QRectF(0.0, self.rect().center().y() - 8.0, metrics.horizontalAdvance(self.text()) + 10.0, 16.5)
            fill = QLinearGradient(box.topLeft(), box.topRight())
            peak = min(255, bottom[3] + lift)
            start = min(255, top[3] + lift)
            fill.setColorAt(0.0, QColor(top[0], top[1], top[2], 0))
            fill.setColorAt(0.14, QColor(top[0], top[1], top[2], start))
            fill.setColorAt(0.62, QColor(bottom[0], bottom[1], bottom[2], peak))
            fill.setColorAt(1.0, QColor(bottom[0], bottom[1], bottom[2], 0))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(fill)
            painter.drawRoundedRect(box, 3.0, 3.0)
            if edge[3]:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(QColor(edge[0], edge[1], edge[2], min(255, edge[3] + lift // 2)), 0.6))
                painter.drawRoundedRect(box.adjusted(0.4, 0.4, -0.4, -0.4), 3.0, 3.0)
        x = 4.0
        y = self.rect().center().y() + (metrics.ascent() - metrics.descent()) / 2
        if self.isDown():
            y += 0.6
        painter.setPen(color)
        painter.drawText(QPointF(x, y), self.text())
        if active or hovered:
            # Small gold lozenge closing the name: a restrained "this one is pinned" mark.
            mark_x = metrics.horizontalAdvance(self.text()) + 6.0
            painter.save()
            painter.translate(mark_x, self.rect().center().y() + 0.3)
            painter.rotate(45)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(176, 143, 80, 225 if active else 120))
            painter.drawRect(QRectF(-2.0, -2.0, 4.0, 4.0))
            painter.restore()


class LacquerButton(QPushButton):
    def __init__(self, text):
        super().__init__(text)
        self.setObjectName("primary")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def sizeHint(self):
        size = super().sizeHint()
        size.setWidth(max(size.width() + 42, 204))
        size.setHeight(max(size.height(), 54))
        return size

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        rect = QRectF(self.rect()).adjusted(2, 2, -2, -3)
        path = self.outline(rect)
        if self.isEnabled():
            option = QStyleOptionButton()
            self.initStyleOption(option)
            hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
            colors = (
                ("#1f4e49", "#123532") if self.isDown() else
                ("#3a7a71", "#215049") if hovered else ("#2c625c", "#194440")
            )
            edge, text_color = "#e2c88a", "#fbf2d8"
        else:
            colors = ("#7f8a82", "#5e6a63")
            edge, text_color = "#c6c8b8", "#f1ebd6"

        painter.fillPath(path.translated(0, 2.2), QColor(19, 24, 18, 58))
        painter.fillPath(path, gradient(rect, *colors))
        sheen = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        sheen.setColorAt(0.0, QColor(226, 246, 228, 78 if self.isEnabled() else 18))
        sheen.setColorAt(0.42, QColor(255, 236, 192, 0))
        painter.save()
        painter.setClipPath(path)
        painter.fillRect(rect, sheen)
        painter.restore()

        painter.setPen(QPen(QColor(edge), 1.15))
        painter.drawPath(path)
        painter.setPen(QPen(QColor("#fae2a4"), 0.7))
        painter.drawPath(self.outline(rect.adjusted(2.4, 2.4, -2.4, -2.4)))

        font = self.font()
        font.setPixelSize(18)
        font.setWeight(font.Weight.DemiBold)
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.6)
        painter.setFont(font)
        metrics = painter.fontMetrics()
        content_width = 27 + metrics.horizontalAdvance(self.text())
        origin = rect.center().x() - content_width / 2
        center_y = rect.center().y()
        draw_icon(painter, "crossed_swords", QRectF(origin, center_y - 11, 22, 22), text_color, "#efd08c")
        painter.setPen(QColor(text_color))
        painter.drawText(QPointF(origin + 29, center_y + (metrics.ascent() - metrics.descent()) / 2), self.text())
        if self.hasFocus():
            painter.setPen(QPen(QColor("#ffe9ab"), 0.9, Qt.PenStyle.DashLine))
            painter.drawPath(self.outline(rect.adjusted(5, 5, -5, -5)))

    @staticmethod
    def outline(rect):
        x, y, right, bottom = rect.left(), rect.top(), rect.right(), rect.bottom()
        path = QPainterPath(QPointF(x + 14, y))
        path.lineTo(right - 14, y)
        path.quadTo(right - 10, y + 1, right - 8, y + 5.5)
        path.lineTo(right, (y + bottom) / 2)
        path.lineTo(right - 8, bottom - 5.5)
        path.quadTo(right - 10, bottom - 1, right - 14, bottom)
        path.lineTo(x + 14, bottom)
        path.quadTo(x + 10, bottom - 1, x + 8, bottom - 5.5)
        path.lineTo(x, (y + bottom) / 2)
        path.lineTo(x + 8, y + 5.5)
        path.quadTo(x + 10, y + 1, x + 14, y)
        path.closeSubpath()
        return path
