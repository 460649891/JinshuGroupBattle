"""Qt interface for the Jinshu group battle utility."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from html import escape
from pathlib import Path
import sys
from uuid import uuid4

from PySide6.QtCore import QAbstractTableModel, QLocale, QModelIndex, QPointF, QRectF, QSize, QSortFilterProxyModel, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontDatabase, QFontMetrics, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QPalette
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QPushButton,
    QScrollArea, QSizePolicy, QStyle, QStyledItemDelegate, QStyleOptionViewItem, QTableView,
    QTextBrowser, QVBoxLayout, QWidget,
)

import GameSession as session
import GroupBattle as battle
from RoleEffects import RoleEffects
from WuxiaTheme import (
    LANDSCAPE, STYLES, CountBadge, EffectButton, IconButton, IconMark, InkNameLabel, JadeButton,
    JadeHeader, LacquerButton, PaperCard, ScenicCanvas, SealMark, ThreadLine, TitleBand,
    TopScroll, draw_icon, grade_stylesheet, grade_tier_for_level, icon_for_text, icon_pixmap, GradeLabel,
)

USER_ROLE = Qt.ItemDataRole.UserRole
PLACEHOLDER_ROLE = Qt.ItemDataRole.UserRole + 1
ROW_HEADERS = ("序号", "名称", "称号", "等级", "轻功")
MAX_ASSISTS = len(battle.LEFT_POINTS)
BODY_FONT = "Microsoft YaHei UI"
NUMBER_FONT = "Consolas"
SONG_FONT = "华文中宋"


def label(text="", style="", wrap=False):
    widget = QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setObjectName(style)
    widget.setWordWrap(wrap)
    return widget


def button(text, action, style="", compact=False):
    icon_name = icon_for_text(text)
    if style == "effect":
        widget = EffectButton(text)
    elif style:
        widget = QPushButton(text)
    else:
        widget = JadeButton(text, icon_name, compact)
    widget.setObjectName(style)
    if style in ("link", "subtleLink", "saveButton", "bandLink") and icon_name:
        icon_color = (
            "#f3e6c4" if style == "saveButton" else
            "#2b545b" if style == "bandLink" else
            "#5a757a" if style == "subtleLink" else "#7f6c48"
        )
        size = 14 if style in ("subtleLink", "bandLink") else 15
        widget.setIcon(QIcon(icon_pixmap(icon_name, size, icon_color)))
        widget.setIconSize(QSize(size, size))
    widget.clicked.connect(action)
    if style in ("link", "subtleLink", "effect", "bandLink", "saveButton"):
        widget.setCursor(Qt.CursorShape.PointingHandCursor)
    return widget


def panel(style="panel", margins=(14, 12, 14, 12), spacing=8):
    frame = QFrame()
    frame.setObjectName(style)
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(*margins)
    layout.setSpacing(spacing)
    return frame, layout


def heading_band(title, tone="jade", emblem=None, variant="main"):
    band = TitleBand(tone, emblem or icon_for_text(title), variant=variant)
    row = QHBoxLayout(band)
    row.setContentsMargins(33 if variant == "sub" else 36, 1, 8, 1)
    row.setSpacing(8)
    row.addWidget(label(title, "bandSubTitle" if variant == "sub" else "bandTitle"))
    row.addStretch(1)
    return band, row


def _realm_font(size):
    font = QFont("STXingkai")
    font.setPixelSize(size)
    font.setWeight(QFont.Weight.Medium)
    return font


# 境界配色：蓄气白、开窍蓝、九窍绿、外景金、法身红
REALM_COLORS = {
    "蓄气": "#1d241f",
    "开窍": "#2f4d68",
    "九窍": "#2f5a44",
    "外景": "#7b5a24",
    "法身": "#7a2f2a",
}


def realm_of(level):
    """等级 → 境界（大境界, 小境界）；小境界取该档下沿。"""
    if level >= 140:
        return "法身", ""
    if level >= 120:
        sub = ("第三天梯" if level >= 135 else
               "第二天梯" if level >= 130 else
               "第一天梯" if level >= 125 else "初凝窍穴")
        return "外景", sub
    if level >= 100:
        sub = ("返璞归真" if level >= 115 else
               "天人合一" if level >= 110 else
               "天人交感" if level >= 105 else "初入九窍")
        return "九窍", sub
    if level >= 80:
        sub = ("八窍" if level >= 95 else
               "六至七窍" if level >= 90 else
               "四至五窍" if level >= 85 else "一至三窍")
        return "开窍", sub
    return "蓄气", ""


def section_heading(title, layout, hint=None):
    row = QHBoxLayout()
    row.setContentsMargins(0, 3, 0, 0)
    row.setSpacing(6)
    icon_name = icon_for_text(title)
    if icon_name:
        row.addWidget(IconMark(icon_name, "#9c804c", size=15))
    row.addWidget(label(title, "section"))
    row.addWidget(ThreadLine(), 1)
    if hint:
        row.addWidget(label(hint, "quiet"))
    layout.addLayout(row)


def stat_block(entries, parent):
    """Six core stats on one plate: combat row first, aptitude row beneath."""
    frame = QFrame()
    frame.setObjectName("statBlock")
    grid = QGridLayout(frame)
    grid.setContentsMargins(11, 6, 11, 6)
    grid.setHorizontalSpacing(10)
    grid.setVerticalSpacing(3)
    for column in (3, 7):
        divider = QFrame()
        divider.setObjectName("statDivider")
        divider.setFixedWidth(1)
        grid.addWidget(divider, 0, column, 2, 1)
    for index, (name, value) in enumerate(entries):
        row, col = divmod(index, 3)
        base = col * 4
        grid.setColumnMinimumWidth(base, 38)
        value_widget = label(str(value), "statNumber")
        value_widget.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        grid.addWidget(label(name, "muted"), row, base)
        grid.addWidget(value_widget, row, base + 1)
        grid.setColumnStretch(base + 2, 1)
    parent.addWidget(frame)


def grid_values(entries, parent, columns=2, show_icons=False, compact=False, label_width=None):
    """Even label/value cells; three-abreast keeps long attribute lists out of the scroll."""
    grid = QGridLayout()
    grid.setHorizontalSpacing(8 if columns >= 3 else 10)
    grid.setVerticalSpacing(6 if compact else 7)
    entries = list(entries)
    for index, (name, value) in enumerate(entries):
        row, col = divmod(index, columns)
        text = str(value)
        is_empty = text in ("无", "未装备", "套装资料不可用", "")
        value_style = "mutedValue" if is_empty else (
            "fieldValue" if compact else ("statQuiet" if columns >= 3 else "statNumber"))
        if columns >= 3:
            # Each field owns one equally stretched column. A fixed label width
            # inside the cell keeps every value line starting at the same x,
            # regardless of how short or long the numbers are.
            cell = QWidget()
            cell_layout = QHBoxLayout(cell)
            cell_layout.setContentsMargins(0, 0, 0, 0)
            cell_layout.setSpacing(6)
            key = label(name, "muted")
            key.setFixedWidth(label_width or 30)
            value_widget = label(text, value_style)
            value_widget.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            # Values never exceed five glyphs; pinning the width stops long
            # item names from pushing later columns out of alignment.
            value_widget.setFixedWidth(QFontMetrics(value_widget.font()).horizontalAdvance("碧玉打狗棒") + 4)
            cell_layout.addWidget(key)
            cell_layout.addWidget(value_widget)
            grid.addWidget(cell, row, col)
            grid.setColumnStretch(col, 1)
            continue
        base = col * 3
        key = label(name, "muted")
        value_widget = label(text, value_style)
        value_widget.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        grid.setColumnMinimumWidth(base, label_width or 30)
        grid.addWidget(key, row, base)
        grid.addWidget(value_widget, row, base + 1)
        grid.setColumnStretch(base + 2, 1)
    parent.addLayout(grid)


class RosterModel(QAbstractTableModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.roles = []

    def set_roles(self, roles):
        self.beginResetModel()
        self.roles = roles
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.roles)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(ROW_HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return ROW_HEADERS[section]
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        number, name, title, stats = self.roles[index.row()]
        if role == Qt.ItemDataRole.DisplayRole:
            return (number, name, title, stats["等级"], stats["轻功"])[index.column()]
        if role == USER_ROLE:
            return number
        if role == Qt.ItemDataRole.ToolTipRole and index.column() == 1:
            return title or None
        if role == Qt.ItemDataRole.TextAlignmentRole and index.column() != 1:
            return Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        return None


class RosterFilter(QSortFilterProxyModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.query = ""
        self.setSortLocaleAware(True)

    def set_query(self, query):
        self.query = query.strip().casefold()
        self.invalidateFilter()

    def filterAcceptsRow(self, source_row, _parent):
        number, name, title, _ = self.sourceModel().roles[source_row]
        return (self.query in name.casefold() or self.query in title.casefold()
                or self.query in str(number))


class RosterDelegate(QStyledItemDelegate):
    """Paint a single continuous jade selection across the roster row."""

    def paint(self, painter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        last_col = len(ROW_HEADERS) - 1
        col = index.column()
        # Only inset outer row ends and top/bottom so adjacent cells join seamlessly with zero vertical seams.
        rect = QRectF(option.rect).adjusted(
            1.5 if col == 0 else 0.0,
            1.0,
            -1.5 if col == last_col else 0.0,
            -1.0,
        )
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
        radius = 6.0

        def row_slice_path(box):
            path = QPainterPath()
            if col == 0:
                path.moveTo(box.left() + radius, box.top())
                path.lineTo(box.right(), box.top())
                path.lineTo(box.right(), box.bottom())
                path.lineTo(box.left() + radius, box.bottom())
                path.quadTo(box.left(), box.bottom(), box.left(), box.bottom() - radius)
                path.lineTo(box.left(), box.top() + radius)
                path.quadTo(box.left(), box.top(), box.left() + radius, box.top())
                path.closeSubpath()
            elif col == last_col:
                path.moveTo(box.left(), box.top())
                path.lineTo(box.right() - radius, box.top())
                path.quadTo(box.right(), box.top(), box.right(), box.top() + radius)
                path.lineTo(box.right(), box.bottom() - radius)
                path.quadTo(box.right(), box.bottom(), box.right() - radius, box.bottom())
                path.lineTo(box.left(), box.bottom())
                path.closeSubpath()
            else:
                path.addRect(box)
            return path

        if selected:
            grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            grad.setColorAt(0.0, QColor("#e7f2ea"))
            grad.setColorAt(0.45, QColor("#d6e8dd"))
            grad.setColorAt(1.0, QColor("#c9dfd5"))
            painter.fillPath(row_slice_path(rect), grad)
            # Soft inner top highlight + fine continuous outer gold edge (no vertical cell lines).
            painter.setPen(QPen(QColor(255, 255, 248, 165), 0.9))
            painter.drawLine(
                QPointF(rect.left() + (radius if col == 0 else 0.0), rect.top() + 1.6),
                QPointF(rect.right() - (radius if col == last_col else 0.0), rect.top() + 1.6),
            )
            painter.setPen(QPen(QColor(170, 140, 78, 190), 0.85))
            painter.drawLine(
                QPointF(rect.left() + (radius if col == 0 else 0.0), rect.top()),
                QPointF(rect.right() - (radius if col == last_col else 0.0), rect.top()),
            )
            painter.drawLine(
                QPointF(rect.left() + (radius if col == 0 else 0.0), rect.bottom()),
                QPointF(rect.right() - (radius if col == last_col else 0.0), rect.bottom()),
            )
            if col == 0:
                arc = QPainterPath(QPointF(rect.left() + radius, rect.top()))
                arc.quadTo(rect.left(), rect.top(), rect.left(), rect.top() + radius)
                arc.lineTo(rect.left(), rect.bottom() - radius)
                arc.quadTo(rect.left(), rect.bottom(), rect.left() + radius, rect.bottom())
                painter.drawPath(arc)
                # Thin gold tick marks the active row without reintroducing cell borders.
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(176, 143, 80, 200))
                painter.drawRoundedRect(
                    QRectF(rect.left() + 3.0, rect.top() + 6.0, 2.0, rect.height() - 12.0), 1.0, 1.0)
            elif col == last_col:
                arc = QPainterPath(QPointF(rect.right() - radius, rect.top()))
                arc.quadTo(rect.right(), rect.top(), rect.right(), rect.top() + radius)
                arc.lineTo(rect.right(), rect.bottom() - radius)
                arc.quadTo(rect.right(), rect.bottom(), rect.right() - radius, rect.bottom())
                painter.drawPath(arc)
        elif hovered:
            painter.fillPath(row_slice_path(rect), QColor(224, 238, 228, 150))
        elif index.row() % 2:
            painter.fillPath(row_slice_path(rect), QColor(244, 248, 241, 68))

        text = index.data(Qt.ItemDataRole.DisplayRole)
        if text is not None:
            font = QFont(option.font)
            if col == 1:
                font.setWeight(QFont.Weight.Medium)
            elif col != 2:
                font.setFamily(NUMBER_FONT)
            painter.setFont(font)
            if col == 2:
                painter.setPen(QColor("#4d635f" if not selected else "#2f5148"))
            else:
                painter.setPen(QColor("#163a42" if selected else "#253b41"))
            text_rect = QRectF(option.rect).adjusted(9 if col != 0 else 7, 0, -9, 0)
            alignment = Qt.AlignmentFlag.AlignVCenter
            alignment |= Qt.AlignmentFlag.AlignLeft if col in (1, 2) else Qt.AlignmentFlag.AlignRight
            shown = str(text)
            if col in (1, 2):
                shown = QFontMetrics(font).elidedText(shown, Qt.TextElideMode.ElideRight, int(text_rect.width()))
            painter.drawText(text_rect, alignment, shown)
        painter.restore()


class TeamMemberDelegate(QStyledItemDelegate):
    """Render assist list entries with clear hierarchy between name and role ID."""

    def __init__(self, side, parent=None):
        super().__init__(parent)
        self.side = side

    def sizeHint(self, option, index):
        hint = super().sizeHint(option, index)
        hint.setHeight(max(hint.height(), 26))
        return hint

    def paint(self, painter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(option.rect).adjusted(1.5, 1.0, -1.5, -1.0)
        if index.data(PLACEHOLDER_ROLE):
            slot = QPainterPath()
            slot.addRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), 5, 5)
            painter.fillPath(slot, QColor(255, 255, 253, 82))
            painter.setPen(QPen(QColor(126, 158, 166, 56), 0.85, Qt.PenStyle.DashLine))
            text_color = QColor(104, 136, 142, 108)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(slot)
            font = QFont(option.font)
            font.setPointSizeF(max(8.0, option.font.pointSizeF() - 2.0))
            painter.setFont(font)
            painter.setPen(text_color)
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "待命")
            painter.restore()
            return
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
        path = QPainterPath()
        path.addRoundedRect(rect, 5, 5)
        if selected:
            fill = QColor("#d9eaed")
            edge = QColor("#8fb2ba")
            painter.fillPath(path, fill)
            painter.setPen(QPen(edge, 0.85))
            painter.drawPath(path)
        elif hovered:
            painter.fillPath(path, QColor(226, 238, 235, 160))
        elif index.row() % 2:
            painter.fillPath(path, QColor(255, 255, 253, 75))

        name = str(index.data(Qt.ItemDataRole.DisplayRole) or "")
        number = index.data(USER_ROLE)
        inner = rect.adjusted(8, 0, -8, 0)
        name_font = QFont(option.font)
        name_font.setWeight(QFont.Weight.DemiBold if selected else QFont.Weight.Medium)
        painter.setFont(name_font)
        painter.setPen(QColor("#173a48" if selected else "#22383e"))
        id_text = f"#{number}" if number is not None else ""
        id_font = QFont(option.font)
        id_font.setFamily(NUMBER_FONT)
        id_font.setPointSizeF(max(8.5, option.font.pointSizeF() - 1.0))
        id_width = QFontMetrics(id_font).horizontalAdvance(id_text) + 8 if id_text else 0
        name_rect = inner.adjusted(0, 0, -id_width, 0)
        elided_name = QFontMetrics(name_font).elidedText(name, Qt.TextElideMode.ElideRight, int(name_rect.width()))
        painter.drawText(name_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, elided_name)
        if id_text:
            painter.setFont(id_font)
            painter.setPen(QColor("#5b747a" if selected else "#7b8989"))
            painter.drawText(inner, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, id_text)
        painter.restore()


class RolePanel(PaperCard):
    def __init__(self, landscape):
        super().__init__(landscape, "jade")
        self.role = None
        self._model = None
        self._resources = None
        self.setMinimumHeight(160)
        # Three-abreast fields need room for the longest game item name (5 glyphs).
        self.setMinimumWidth(380)
        self.layout_box = QVBoxLayout(self)
        self.layout_box.setContentsMargins(12, 10, 12, 12)
        self.layout_box.setSpacing(8)
        band, header = heading_band("人物详情")
        self.badge = label(style="roleNumber")
        header.addWidget(self.badge, 0, Qt.AlignmentFlag.AlignVCenter)
        self.badge.hide()
        self.layout_box.addWidget(band)
        self.scroll = QScrollArea()
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setWidgetResizable(True)
        self.scroll.viewport().setAutoFillBackground(False)
        self.layout_box.addWidget(self.scroll, 1)
        self.pinned, pin_layout = panel("pinPanel", (10, 5, 10, 7), 2)
        pin_bar = QHBoxLayout()
        self.pin_title = label(style="section")
        pin_bar.addWidget(self.pin_title, 1)
        pin_bar.addWidget(button("收起说明", self.unpin, "link"))
        pin_layout.addLayout(pin_bar)
        self.pin_text = QTextBrowser()
        self.pin_text.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.pin_text.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.pin_text.setFixedHeight(48)
        pin_layout.addWidget(self.pin_text)
        self.layout_box.addWidget(self.pinned)
        self.pinned.hide()
        self.update_role(None, None, None)

    def unpin(self):
        self.pinned.hide()
        for other in self.findChildren(EffectButton):
            other.set_pinned(False)

    def pin_effect(self, source, title, text):
        for other in self.findChildren(EffectButton):
            other.set_pinned(other is source)
        self.pin(title, text)

    def pin(self, title, text):
        self.pin_title.setText(title)
        self.pin_text.setPlainText(text)
        self.pinned.show()
        QTimer.singleShot(0, self.fit_pin_text)

    def fit_pin_text(self):
        if not self.pinned.isVisible():
            return
        document = self.pin_text.document()
        document.setTextWidth(max(140, self.pin_text.viewport().width()))
        ideal = document.size().height() + 2 * document.documentMargin() + 4
        cap = max(64, int(self.height() * 0.42))
        target = int(min(max(34, ideal), cap))
        if abs(self.pin_text.height() - target) > 1:
            self.pin_text.setFixedHeight(target)
            self.pinned.adjustSize()
            self.pinned.layout().activate()
            self.layout_box.activate()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.pinned.isVisible():
            self.fit_pin_text()

    def effect_rows(self, layout, effects, extra=None):
        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(4)
        grid.setColumnMinimumWidth(0, 40)
        grid.setColumnMinimumWidth(3, 40)
        for index, (kind, effect) in enumerate(effects.items()):
            row, col = divmod(index, 2)
            base = col * 3
            grid.setColumnStretch(base + 2, 1)
            grid.addWidget(label(kind, "muted"), row, base)
            if effect.text:
                summary = f"{kind} · {effect.name}"
                name = EffectButton(effect.name)
                if kind in ("内功", "轻功") and effect.skill_id \
                        and self._resources is not None and self._model is not None:
                    name.set_grade(self._resources.skill_grade(self._model, effect.skill_id))
                name.clicked.connect(
                    lambda _=False, b=name, s=summary, t=effect.text: self.pin_effect(b, s, t))
                lines = escape(effect.text).replace("\n", "<br>")
                name.setToolTip(f'<div style="max-width:300px; white-space:normal;">{lines}</div>')
                name.setAccessibleName(summary)
            else:
                weak = effect.name in ("无", "套装资料不可用", "未装备", "")
                name = label(effect.name, "mutedValue" if weak else "fieldValue")
            grid.addWidget(name, row, base + 1)
        if extra:
            kind, name, power, tip, tier = extra
            tail = (len(effects) + 1) // 2
            grid.addWidget(label(kind, "muted"), tail, 0)
            name_label = GradeLabel(name, tier)
            name_label.setToolTip(tip)
            grid.addWidget(name_label, tail, 1)
            grid.addWidget(label("威力", "muted"), tail, 3)
            power_label = label(power, "specialtyPower")
            power_label.setToolTip(tip)
            grid.addWidget(power_label, tail, 4)
        layout.addLayout(grid)

    def update_role(self, entry, model, resources):
        updated_role = entry[0] if entry is not None else None
        if updated_role != self.role:
            self.pinned.hide()
        self.role = updated_role
        self._model = model
        self._resources = resources
        body = QWidget()
        body.setObjectName("roleSheet")
        content = QVBoxLayout(body)
        content.setContentsMargins(7, 2, 12, 6)
        content.setSpacing(7)
        if entry is None:
            self.badge.hide()
            content.addWidget(label("从人物库选一名角色查看资料。", "muted", wrap=True))
        else:
            number, name, _, stats = entry
            title_bar = QHBoxLayout()
            title_bar.setContentsMargins(0, 4, 0, 0)
            role_name = InkNameLabel(name)
            role_name.setObjectName("roleName")
            role_name.setMinimumHeight(50)
            role_name.setFixedWidth(190)
            title_bar.addWidget(role_name, 0)
            title_bar.addSpacing(8)
            self.badge.setText(f"#{number} · {stats['等级']} 级")
            self.badge.show()
            # 序号 0 的主角按 等级 + 50 折算境界。
            realm_level = stats["等级"] + (50 if number == 0 else 0)
            major, sub = realm_of(realm_level)
            realm_text = f"{major}·{sub}" if sub else major
            realm_size = 26
            realm_tag = QLabel(realm_text)
            realm_tag.setFont(_realm_font(realm_size))
            realm_tag.setObjectName("roleRealm")
            realm_color = REALM_COLORS.get(major, "#1d241f")
            realm_tag.setStyleSheet(
                f'font-family: "STXingkai"; font-size: {realm_size}px; font-weight: 500; '
                f'color: {realm_color}; background: transparent;')
            realm_tag.setFixedHeight(50)
            realm_tag.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            realm_tag.setToolTip(
                f"等级 {stats['等级']}"
                + ("（境界按 +50 折算）" if number == 0 else "")
                + f" · {realm_text}")
            title_bar.addWidget(realm_tag, 0)
            title_bar.addStretch(1)
            content.addLayout(title_bar)
            content.addSpacing(2)
            gauge_row = QHBoxLayout()
            gauge_row.setSpacing(8)
            for col, key in enumerate(("生命", "内力")):
                card = QFrame()
                card.setObjectName("vitalCard")
                card.setProperty("kind", ("life", "qi")[col])
                card_layout = QVBoxLayout(card)
                card_layout.setContentsMargins(10, 6, 9, 7)
                card_layout.setSpacing(1)
                card_heading = QHBoxLayout()
                card_heading.setSpacing(5)
                card_heading.addWidget(IconMark(icon_for_text(key), ("#9f783e", "#4a847c")[col], size=17))
                card_heading.addWidget(label(key, "muted"), 1)
                card_layout.addLayout(card_heading)
                value = label(stats[key], "numeric")
                value.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter)
                card_layout.addWidget(value)
                gauge_row.addWidget(card, 1)
            content.addLayout(gauge_row)
            stat_block([(key, stats[key]) for key in ("攻击", "防御", "轻功", "资质", "体质", "武常")], content)
            if resources is None:
                content.addWidget(label("正在读取称号和功法说明…", "muted"))
            else:
                try:
                    personal, suit = resources.for_role(model, number)
                except ValueError as error:
                    content.addWidget(label(str(error), "muted", wrap=True))
                else:
                    specialty = resources.specialty(model, number)
                    extra = None
                    if specialty:
                        art, base_power, art_id = specialty
                        pairs = resources.power_pairs(model, number, art_id) if base_power else []
                        pair_sum = sum(bonus for kind, _, bonus in pairs if kind != "称号")
                        title_sum = sum(bonus for kind, _, bonus in pairs if kind == "称号")
                        total = round(base_power * 1.2) + pair_sum + title_sum
                        tip_lines = [f"基础威力 {base_power}"]
                        if base_power:
                            tip_lines.append(f"专精 ×1.20 → {round(base_power * 1.2)}")
                        tip_lines += [f"{kind} · {name} +{bonus}" for kind, name, bonus in pairs if kind != "称号"]
                        tip_lines += [f"{kind} · {name} +{bonus}" for kind, name, bonus in pairs if kind == "称号"]
                        tip_lines.append(f"合计 {total}")
                        if not pairs:
                            tip_lines.append("当前装备与功法没有配合加成")
                        level = resources.manual_level(model, art_id)
                        if level:
                            tip_lines.insert(1, f"武学 +{level}")
                        extra = ("专精", art, str(total) if total else "—", "<br>".join(tip_lines),
                                 grade_tier_for_level(level))
                    section_heading("称号与功法", content, "悬停查看 · 点击固定")
                    self.effect_rows(content, personal, extra)
                    section_heading("装备套装", content)
                    self.effect_rows(content, suit)
                    if resources.errors:
                        content.addWidget(label("部分游戏效果资料未能读取。", "muted", wrap=True))
            section_heading("装备", content)
            grid_values(((key, stats[key]) for key in ("武器", "防具", "坐骑")),
                        content, columns=3, compact=True)
            section_heading("其他属性", content)
            grid_values(((key, stats[key]) for key, _ in battle.DETAIL_FIELDS
                         if key not in ("等级", "攻击", "防御", "轻功", "武常", "体力", "受伤", "中毒", "资质", "体质")),
                        content, columns=3)
        content.addStretch(1)
        self.scroll.setWidget(body)


class TeamCard(PaperCard):
    action = Signal(str, int)
    inspect = Signal(int)

    def __init__(self, side, landscape):
        tone = "blue"
        super().__init__(landscape, tone, ornament=False)
        self.side = side
        self.setObjectName("teamCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 6, 10, 7)
        layout.setSpacing(4)
        band, header = heading_band(("左阵", "右阵")[side], tone, variant="sub")
        self.count = CountBadge()
        header.addWidget(self.count)
        layout.addWidget(band)
        captain, captain_layout = panel("captainCard", (8, 5, 6, 5), 1)
        captain.setProperty("side", ("left", "right")[side])
        captain.setProperty("empty", "false")
        self.captain_card = captain
        captain_row = QHBoxLayout()
        captain_row.setSpacing(5)
        self.captain_icon = IconMark("crown", ("#8ea9ab", "#b0978f")[side], "#b79b60", size=14)
        self.captain_icon.setVisible(False)
        captain_row.addWidget(self.captain_icon)
        self.captain_tag = label("核心", "captainTag")
        self.captain_tag.setProperty("side", ("left", "right")[side])
        captain_row.addWidget(self.captain_tag)
        self.captain_name = label("", "fieldValue")
        self.captain_name.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
        captain_row.addWidget(self.captain_name)
        self.captain_id = label("", "captainId")
        captain_row.addWidget(self.captain_id)
        captain_row.addStretch(1)
        self.copy = IconButton("copy", "录下核心序号", 21, "#547075")
        self.copy.clicked.connect(lambda: self.action.emit("copy", self.side))
        self.clear = IconButton("clear", "撤下核心", 21, "#8a6058")
        self.clear.clicked.connect(lambda: self.action.emit("clear", self.side))
        captain_row.addWidget(self.copy)
        captain_row.addWidget(self.clear)
        captain_layout.addLayout(captain_row)
        layout.addWidget(captain)
        assists = QHBoxLayout()
        self.assists_count = label(style="muted")
        assists.addWidget(self.assists_count, 1)
        self.remove = self.control(assists, "撤下选中", "remove", "subtleLink")
        layout.addLayout(assists)
        self.list = QListWidget()
        self.list.setObjectName("assistList")
        self.list.setProperty("side", ("left", "right")[side])
        self.list.setMinimumHeight(134)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.list.setItemDelegate(TeamMemberDelegate(side, self.list))
        self.list.setMouseTracking(True)
        self.list.viewport().setMouseTracking(True)
        self.list.viewport().setAutoFillBackground(False)
        self.list.itemSelectionChanged.connect(self.update_remove)
        self.list.itemClicked.connect(lambda item: self.inspect.emit(item.data(USER_ROLE)))
        layout.addWidget(self.list, 1)
        controls = QHBoxLayout()
        controls.setSpacing(7)
        self.add = self.control(controls, "邀为援手", "add")
        self.choose = self.control(controls, "立为核心", "captain")
        layout.addLayout(controls)

    def control(self, layout, title, action, style=""):
        control = button(title, lambda: self.action.emit(action, self.side), style, compact=True)
        if isinstance(control, JadeButton) and action in ("add", "captain"):
            control.setProperty("side", ("left", "right")[self.side])
        layout.addWidget(control)
        return control

    def update_remove(self):
        self.remove.setEnabled(bool(self.list.selectedItems()))

    def refresh(self, roles, captain, assists):
        self.count.set_counts(len(assists) + (captain is not None), MAX_ASSISTS + 1)
        self.assists_count.setText(f"援手 {len(assists)} / {MAX_ASSISTS}")
        if captain is None:
            self.captain_name.setText("尚未择定核心")
            self.captain_name.setObjectName("mutedValue")
            self.captain_id.setText("")
            self.captain_name.setToolTip("")
        else:
            captain_label = roles[captain][1]
            self.captain_name.setText(captain_label)
            self.captain_name.setObjectName("fieldValue")
            self.captain_id.setText(f"#{captain}")
            self.captain_name.setToolTip(f"{captain_label} #{captain}")
        self.captain_name.style().unpolish(self.captain_name)
        self.captain_name.style().polish(self.captain_name)
        self.captain_card.setProperty("empty", "true" if captain is None else "false")
        self.captain_card.style().unpolish(self.captain_card)
        self.captain_card.style().polish(self.captain_card)
        self.captain_icon.setVisible(captain is None)
        self.captain_tag.setVisible(captain is not None)
        self.captain_id.setVisible(captain is not None)
        self.copy.setVisible(captain is not None)
        self.clear.setVisible(captain is not None)
        self.list.clear()
        for number in assists:
            _, name, title, _ = roles[number]
            item = QListWidgetItem(name, self.list)
            item.setData(USER_ROLE, number)
            item.setToolTip(title)
        # Empty slots stay visible as quiet dashed placeholders instead of dead white space.
        for _ in range(MAX_ASSISTS - len(assists)):
            holder = QListWidgetItem("", self.list)
            holder.setFlags(Qt.ItemFlag.NoItemFlags)
            holder.setData(PLACEHOLDER_ROLE, True)
        self.update_remove()


class GroupWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("金书红颜录 · 群战")
        self.setMinimumSize(742, 552)
        self.landscape = QPixmap(str(LANDSCAPE))
        self.roles = {}
        self.model = None
        self.save_path = None
        self.game_slot = None
        self.source_hash = None
        self.sides = [[], []]
        self.captains = [None, None]
        self.detail_id = None
        self.narrow = False
        self.pool = ThreadPoolExecutor(max_workers=2)
        self.effects = None
        self.effect_job = self.pool.submit(RoleEffects, battle.GAME)
        self.process = None
        self.request_token = None
        self.request_phase = None
        self.active = None
        self.active_config = {}
        self.make_ui()
        self.resize_to_screen()
        self.restore_preferences()
        self.refresh_teams()
        self.selection_changed()
        self.refresh_launch()
        self.game_timer = QTimer(self, timeout=self.refresh_launch, interval=1100)
        self.game_timer.start()
        self.jobs_timer = QTimer(self, timeout=self.poll_jobs, interval=100)
        self.jobs_timer.start()

    def make_ui(self):
        canvas = ScenicCanvas(self.landscape)
        self.setCentralWidget(canvas)
        page = QVBoxLayout(canvas)
        page.setContentsMargins(15, 9, 15, 13)
        page.setSpacing(9)
        top = QHBoxLayout()
        top.setSpacing(7)
        masthead = label("金书红颜录·群战", "appTitle")
        masthead_font = masthead.font()
        masthead_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, -1.8)
        masthead.setFont(masthead_font)
        masthead.setMinimumHeight(54)
        top.addSpacing(8)
        top.addWidget(masthead)
        top.addWidget(SealMark(), 0, Qt.AlignmentFlag.AlignVCenter)
        top.addSpacing(10)
        top.addWidget(TopScroll(), 1, Qt.AlignmentFlag.AlignVCenter)
        top.addSpacing(4)
        dock = QFrame()
        dock.setObjectName("saveDock")
        save_bar = QHBoxLayout(dock)
        save_bar.setContentsMargins(11, 2, 5, 2)
        save_bar.setSpacing(9)
        self.save_name = label("未选择存档", "saveName")
        save_bar.addWidget(self.save_name)
        self.open = button("更换存档…", self.open_save, "saveButton")
        save_bar.addWidget(self.open)
        top.addWidget(dock, 0, Qt.AlignmentFlag.AlignVCenter)
        page.addLayout(top)

        self.body = QHBoxLayout()
        self.body.setSpacing(8)
        page.addLayout(self.body, 1)
        roster_stack = QWidget()
        self.roster_column = QVBoxLayout(roster_stack)
        self.roster_column.setContentsMargins(0, 0, 0, 0)
        self.roster_column.setSpacing(7)
        self.roster_column.addWidget(self.make_roster(), 1)
        self.body.addWidget(roster_stack, 4)
        self.detail = RolePanel(self.landscape)
        self.body.addWidget(self.detail, 4)

        teams = PaperCard(self.landscape)
        teams.setMinimumWidth(272)
        team_box = QVBoxLayout(teams)
        team_box.setContentsMargins(12, 10, 12, 10)
        team_box.setSpacing(7)
        team_band, headline = heading_band("论武列阵")
        self.swap = button("换阵", self.swap_teams, "bandLink")
        self.swap.setToolTip("互换左右两阵")
        headline.addWidget(self.swap)
        team_box.addWidget(team_band)
        team_scroll = QScrollArea()
        team_scroll.setFrameShape(QFrame.Shape.NoFrame)
        team_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        team_scroll.setWidgetResizable(True)
        team_scroll.viewport().setAutoFillBackground(False)
        team_sheet = QWidget()
        team_sheet.setObjectName("teamSheet")
        team_cards = QVBoxLayout(team_sheet)
        team_cards.setContentsMargins(0, 0, 0, 0)
        team_cards.setSpacing(6)
        self.teams = [TeamCard(side, self.landscape) for side in range(2)]
        for team in self.teams:
            team.action.connect(self.team_action)
            team.inspect.connect(self.inspect_role)
            team_cards.addWidget(team, 1)
        team_scroll.setWidget(team_sheet)
        team_box.addWidget(team_scroll, 1)
        self.body.addWidget(teams, 3)

        footer = PaperCard(self.landscape)
        footer_box = QHBoxLayout(footer)
        footer_box.setContentsMargins(14, 6, 10, 7)
        footer_box.setSpacing(10)
        footer_box.addWidget(IconMark("scroll", "#8f7848", size=19))
        messages = QVBoxLayout()
        messages.setSpacing(2)
        self.status = label("选择一个 V5.60C 存档开始。", wrap=True)
        self.instructions = label("从主游戏目录选择存档后启动。", "muted", wrap=True)
        messages.addWidget(self.status)
        messages.addWidget(self.instructions)
        footer_box.addLayout(messages, 1)
        self.return_game = button("返回主游戏", self.bring_back, "link")
        footer_box.addWidget(self.return_game)
        self.launch = LacquerButton("列阵开战")
        self.launch.clicked.connect(self.prepare)
        footer_box.addWidget(self.launch)
        page.addWidget(footer)

    def make_roster(self):
        roster = PaperCard(self.landscape)
        roster.setMinimumWidth(282)
        roster.setMinimumHeight(169)
        layout = QVBoxLayout(roster)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(7)
        band, heading = heading_band("人物库")
        self.detail_toggle = button("展开详情", self.toggle_details, "bandLink")
        self.detail_toggle.setToolTip("展开人物详情")
        self.detail_toggle.setCheckable(True)
        self.detail_toggle.hide()
        heading.addWidget(self.detail_toggle)
        layout.addWidget(band)
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索姓名、称号或序号")
        self.search.setAccessibleName("搜索人物")
        self.search.setClearButtonEnabled(True)
        self.search.setMinimumHeight(34)
        search_palette = self.search.palette()
        search_palette.setColor(QPalette.ColorRole.PlaceholderText, QColor("#6b7f7a"))
        self.search.setPalette(search_palette)
        self.search.addAction(QIcon(icon_pixmap("search", 19, "#4e746f", "#a98f5c")),
                              QLineEdit.ActionPosition.LeadingPosition)
        layout.addWidget(self.search)
        layout.addSpacing(2)
        self.roster_model = RosterModel(self)
        self.proxy = RosterFilter(self)
        self.proxy.setSourceModel(self.roster_model)
        self.table = QTableView()
        self.table.setAccessibleName("人物库")
        table_palette = self.table.palette()
        table_palette.setColor(QPalette.ColorRole.Highlight, Qt.GlobalColor.transparent)
        table_palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#163a42"))
        self.table.setPalette(table_palette)
        self.table.setHorizontalHeader(JadeHeader(Qt.Orientation.Horizontal, self.table))
        self.table.horizontalHeader().setFont(QFont(SONG_FONT, 10, QFont.Weight.DemiBold))
        self.table.setModel(self.proxy)
        self.table.setAlternatingRowColors(True)
        self.table.viewport().setAutoFillBackground(False)
        self.table.setShowGrid(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(29)
        self.table.setSortingEnabled(True)
        self.table.setItemDelegate(RosterDelegate(self.table))
        self.table.setMouseTracking(True)
        self.table.viewport().setMouseTracking(True)
        header = self.table.horizontalHeader()
        header.setSectionsClickable(True)
        header.setSortIndicatorShown(True)
        header.setFixedHeight(35)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        header.setMinimumSectionSize(45)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        for column, width in ((0, 56), (1, 92), (3, 48), (4, 54)):
            self.table.setColumnWidth(column, width)
        self.table.sortByColumn(0, Qt.SortOrder.AscendingOrder)
        layout.addWidget(self.table, 1)
        self.roster_count = label(style="muted")
        layout.addWidget(self.roster_count)
        self.search.textChanged.connect(self.filter_roster)
        self.table.selectionModel().selectionChanged.connect(self.selection_changed)
        self.table.selectionModel().currentChanged.connect(self.selection_changed)
        return roster

    def resize_to_screen(self):
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1310, screen.width() - 32), min(815, screen.height() - 42))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        narrow = event.size().width() < 995
        if narrow == self.narrow:
            return
        self.narrow = narrow
        self.detail.hide()
        if narrow:
            self.body.removeWidget(self.detail)
            self.roster_column.addWidget(self.detail, 1)
        else:
            self.roster_column.removeWidget(self.detail)
            self.body.insertWidget(1, self.detail, 4)
        self.detail_toggle.setVisible(narrow)
        self.toggle_details()

    def toggle_details(self):
        expanded = self.detail_toggle.isChecked()
        self.detail_toggle.setText("收起详情" if expanded else "展开详情")
        self.detail_toggle.setToolTip("收起人物详情" if expanded else "展开人物详情")
        self.detail.setVisible(not self.narrow or expanded)

    def restore_preferences(self):
        previous = battle.read_json(battle.PREFERENCES)
        path = previous.get("save")
        if isinstance(path, str) and path and Path(path).is_file() and battle.save_slot(Path(path)):
            preferred = Path(path)
        else:
            slots = [battle.slot_path(slot) for slot in range(1, 12)]
            preferred = max((file for file in slots if file.is_file()),
                            key=lambda file: file.stat().st_mtime_ns, default=None)
        if preferred is not None:
            self.load_save(preferred, previous.get("teams"), previous.get("captains"))

    def open_save(self):
        directory = battle.SAVE_DIR
        path, _ = QFileDialog.getOpenFileName(self, "选择金书存档", str(directory), "金书存档 (*.zx5)")
        if path:
            self.load_save(Path(path), self.sides, self.captains)

    def load_save(self, path, teams, captains):
        try:
            source = path.read_bytes()
            model = battle.GameSave(source)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "读取存档失败", str(error))
            return False
        roles = [(number, name, title, battle.read_role_details(model, number))
                 for number, name, title in model.roles()]
        self.roles = {entry[0]: entry for entry in roles}
        self.model, self.save_path, self.source_hash = model, path, sha256(source).hexdigest()
        self.game_slot = battle.save_slot(path)
        if self.game_slot is None:
            instructions = "请选择主游戏 save 文件夹里的存档来列阵开战。"
        else:
            slot_label = "自动存档" if self.game_slot == 11 else f"进度{('一', '二', '三', '四', '五', '六', '七', '八', '九', '十')[self.game_slot - 1]}"
            instructions = f"在主游戏读取{slot_label}，按 H 进入论武，按 1 / 2 确认核心，按 3 开战。"
        self.instructions.setText(instructions)
        self.detail.pinned.hide()
        self.restore_teams(teams, captains)
        self.roster_model.set_roles(roles)
        self.search.clear()
        metrics = QFontMetrics(self.save_name.font())
        self.save_name.setText(metrics.elidedText(path.name, Qt.TextElideMode.ElideMiddle, 220))
        self.save_name.setToolTip(str(path))
        self.refresh_teams()
        if self.proxy.rowCount():
            self.table.selectRow(0)
        self.selection_changed()
        self.status.setText(f"已读取 {path.name}")
        self.refresh_launch()
        return True

    def restore_teams(self, teams, captains):
        self.sides, self.captains = [[], []], [None, None]
        seen = set()
        if isinstance(captains, list) and len(captains) == 2:
            for side, number in enumerate(captains):
                if type(number) is int and number in self.roles and number not in seen:
                    self.captains[side] = number
                    seen.add(number)
        if isinstance(teams, list) and len(teams) == 2:
            for source, target in zip(teams, self.sides):
                if not isinstance(source, list):
                    continue
                for number in source:
                    if type(number) is int and number in self.roles and number not in seen and len(target) < MAX_ASSISTS:
                        target.append(number)
                        seen.add(number)

    def filter_roster(self, text):
        self.proxy.set_query(text)
        if not self.selected_roles() and self.proxy.rowCount() == 1:
            self.table.selectRow(0)
        self.selection_changed()

    def selected_roles(self):
        return [index.data(USER_ROLE) for index in self.table.selectionModel().selectedRows()]

    def selection_changed(self, *_):
        selected = self.selected_roles()
        self.roster_count.setText(f"{self.proxy.rowCount():,} 名人物 · 已选 {len(selected)} 人")
        current = self.table.currentIndex().data(USER_ROLE)
        number = current if current in selected else next(iter(selected), None)
        self.inspect_role(number)
        for team in self.teams:
            team.add.setEnabled(bool(selected))
            team.choose.setEnabled(len(selected) == 1)

    def inspect_role(self, number, force=False):
        if force or number != self.detail_id:
            self.detail_id = number
            self.detail.update_role(self.roles.get(number), self.model, self.effects)

    def refresh_teams(self):
        for side, team in enumerate(self.teams):
            team.refresh(self.roles, self.captains[side], self.sides[side])
        self.swap.setEnabled(any(self.sides) or any(n is not None for n in self.captains))
        self.update_launch_button()

    def team_action(self, action, side):
        selected = self.selected_roles()
        captain = self.captains[side]
        team = self.sides[side]
        if action == "add":
            used = set(self.captains + self.sides[0] + self.sides[1])
            add = [number for number in selected if number not in used]
            if not add:
                self.status.setText("所选人物已在本阵中。")
                return
            if len(team) + len(add) > MAX_ASSISTS:
                self.status.setText(f"本阵还可邀入 {MAX_ASSISTS - len(team)} 位援手。请减少选择。")
                return
            team.extend(add)
            self.status.setText(f"已邀入 {len(add)} 位援手。")
        elif action == "captain" and len(selected) == 1:
            number = selected[0]
            if number in self.sides[1 - side] or number == self.captains[1 - side]:
                self.status.setText("该人物已在对方阵中。")
                return
            if number in team:
                team.remove(number)
            self.captains[side] = number
            self.status.setText(f"已立 {self.roles[number][1]} 为核心。")
        elif action == "remove":
            remove = {item.data(USER_ROLE) for item in self.teams[side].list.selectedItems()}
            self.sides[side] = [number for number in team if number not in remove]
            self.status.setText(f"已撤下 {len(remove)} 位援手。")
        elif action == "clear" and captain is not None:
            self.captains[side] = None
            self.status.setText("已撤下核心。")
        elif action == "copy" and captain is not None:
            QApplication.clipboard().setText(str(captain))
            self.status.setText(f"已录下核心序号 {captain}。")
            return
        self.refresh_teams()

    def swap_teams(self):
        self.sides.reverse()
        self.captains.reverse()
        self.refresh_teams()
        self.status.setText("左右两阵已互换。")

    def save_preferences(self):
        if self.save_path:
            battle.write_json(battle.PREFERENCES, {"save": str(self.save_path), "teams": self.sides,
                                                   "captains": self.captains})

    def closeEvent(self, event):
        try:
            self.save_preferences()
        except OSError as error:
            QMessageBox.warning(self, "未能保存阵势", str(error))
        self.pool.shutdown(wait=False, cancel_futures=True)
        super().closeEvent(event)

    def refresh_launch(self):
        self.active = battle.find_game_window()
        self.active_config = battle.read_json(session.SESSION)
        if self.request_token:
            phase = (self.active_config.get("phase")
                     if self.active_config.get("token") == self.request_token else None)
            if phase != self.request_phase:
                self.request_phase = phase
                if phase == "running":
                    status = self.active_config.get("speed_status", "")
                    self.status.setText(f"已打开主游戏。{status}")
                elif phase == "speed":
                    self.status.setText("主游戏已打开，正在设置变速齿轮…")
                elif phase == "starting":
                    self.status.setText("正在打开主游戏…")
            if phase in ("error", "finished"):
                self.status.setText(self.active_config.get("message", "主游戏已退出，原战斗资源已恢复。"))
                self.request_token = None
            elif self.process.poll() is not None:
                if self.process.returncode == 2:
                    self.status.setText("已有群战启动任务正在运行。")
                else:
                    self.status.setText("列阵任务意外退出。请退出游戏后重新列阵开战。")
                self.request_token = None
        self.update_launch_button()

    def active_matches(self):
        return (self.active is not None and self.active_config.get("phase") == "running"
                and self.active_config.get("pid") == self.active[1]
                and self.active_config.get("teams") == self.sides)

    def launch_pending(self):
        return self.request_token is not None and (self.request_phase != "running" or not self.active)

    def update_launch_button(self):
        starting = self.launch_pending()
        needs_restart = bool(self.active and not self.active_matches() and self.game_slot is not None)
        if starting:
            title = "正在准备…"
        elif needs_restart:
            title = "变阵再战"
        elif self.active:
            title = "返回主游戏"
        else:
            title = "列阵开战"
        self.launch.setText(title)
        self.launch.setEnabled(not starting and (self.game_slot is not None or self.active is not None))
        self.open.setEnabled(not starting)
        self.return_game.setVisible(needs_restart and not starting)

    def bring_back(self):
        active = battle.find_game_window()
        if active and battle.show_window(active[0]):
            self.status.setText("已返回主游戏。")
        elif active:
            self.status.setText("主游戏已打开，可从 Windows 任务栏切回。")
        else:
            self.status.setText("当前没有已打开的主游戏。")
        self.refresh_launch()

    def prepare(self):
        self.refresh_launch()
        if self.launch_pending():
            return
        if self.game_slot is None:
            self.bring_back()
            return
        try:
            if sha256(self.save_path.read_bytes()).hexdigest() != self.source_hash:
                if not self.load_save(self.save_path, self.sides, self.captains):
                    return
            self.save_preferences()
            if self.active_matches():
                self.bring_back()
                return
            session.require_game_closed()
            token = uuid4().hex
            self.process = session.request_session(Path(__file__).resolve(), token, self.sides,
                                                   self.game_slot, self.source_hash)
        except OSError as error:
            self.status.setText(str(error))
            return
        self.request_token = token
        self.request_phase = None
        self.status.setText("正在整备论武阵势…")
        self.update_launch_button()

    def poll_jobs(self):
        if self.effects is None and self.effect_job.done():
            self.effects = self.effect_job.result()
            self.inspect_role(self.detail_id, force=True)


def main():
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    QLocale.setDefault(QLocale("zh_CN"))
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setFont(QFont("Microsoft YaHei UI", 10))
    app.setStyleSheet(wuxia_styles())
    window = GroupWindow()
    window.show()
    sys.exit(app.exec())


def wuxia_styles():
    resource = battle.GAME / "resource"

    def family(filename, fallback):
        path = resource / filename
        font_id = QFontDatabase.addApplicationFont(str(path)) if path.is_file() else -1
        families = QFontDatabase.applicationFontFamilies(font_id) if font_id >= 0 else []
        return families[0] if families else fallback

    global BODY_FONT, NUMBER_FONT, SONG_FONT
    BODY_FONT = family("华文细黑.ttf", "Microsoft YaHei UI")
    NUMBER_FONT = family("consola.ttf", "Consolas")
    calligraphy = family("华文行楷.ttf", "KaiTi")
    SONG_FONT = family("华文中宋.ttf", "Noto Serif CJK SC")
    return STYLES + (
        f'\nQWidget {{ font-family: "{BODY_FONT}"; }}'
        f'\nQLabel#appTitle, QLabel#roleName {{ font-family: "{calligraphy}"; }}'
        f'\nQLabel#bandTitle, QLabel#section {{ font-family: "{SONG_FONT}"; }}'
        f'\nQLabel#numeric {{ font-family: "{NUMBER_FONT}"; }}'
    )


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == session.WORKER_ARG:
        sys.exit(session.worker(sys.argv[2]))
    main()
