"""화면 부품: 선택 버튼, 업무 체크 항목, 계산 명세."""
from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import QAbstractButton, QButtonGroup, QGridLayout, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

INK, INK_SOFT, INK_LINE = "#1F2657", "#AEB6DE", "#3A4280"
TEXT, MUTED, LINE, TRACK, HOVER = "#1A1D37", "#5B6178", "#D9DDE8", "#EDEFF6", "#E0E4F0"
MARKER = "#FFE066"  # 법률 문서에 긋는 형광펜 색. 결과를 강조할 때만 쓴다.
FAMILY = "Pretendard"

LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
RIGHT = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
CENTER = Qt.AlignmentFlag.AlignCenter


def font(px, bold=False):
    f = QFont(FAMILY)
    f.setPixelSize(px)
    f.setWeight(QFont.Weight.Bold if bold else QFont.Weight.Medium)
    return f


def split_label(name):
    """'L3 고위험 (+20%)' -> ('L3 고위험', '+20%')"""
    title, _, sub = name.partition(" (")
    return title, sub.rstrip(")")


class PaintedButton(QAbstractButton):
    def __init__(self):
        super().__init__()
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)

    def text_color(self, normal):
        return QColor(normal if self.isEnabled() else "#A9AEC0")

    def draw_focus(self, p, rect, radius):
        if self.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor("#6C7BE0"), 2))
            p.drawRoundedRect(rect.adjusted(1, 1, -1, -1), radius, radius)


class Segment(PaintedButton):
    """제목과 보조 설명이 있는 선택 칸. compact면 한 줄, solid면 남색으로 채운다."""

    def __init__(self, title, sub="", compact=False, solid=False):
        super().__init__()
        self.title, self.sub, self.compact, self.solid = title, sub, compact, solid
        self.setText(f"{title} {sub}".strip())
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def sizeHint(self):
        return QSize(60, 50 if self.sub and not self.compact else 36)

    minimumSizeHint = sizeHint

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect())
        on = self.isChecked()
        main = QColor(INK if self.isEnabled() else "#A9AEC0")
        if on:
            p.setPen(Qt.PenStyle.NoPen if self.solid else QPen(main, 1.6))
            p.setBrush(main if self.solid else QColor("white"))
            p.drawRoundedRect(r.adjusted(.8, .8, -.8, -.8), 7, 7)
        elif self.underMouse() and self.isEnabled():
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(HOVER))
            p.drawRoundedRect(r, 7, 7)
        self.draw_focus(p, r, 7)
        title_color = QColor("white") if on and self.solid else main if on else self.text_color(MUTED)
        p.setPen(title_color)
        p.setFont(font(14, on))
        if not self.sub:
            p.drawText(r, CENTER, self.title)
            return
        if self.compact:
            w = p.fontMetrics().horizontalAdvance(self.title)
            p.setFont(font(12, on))
            gap, sub_w = 7, p.fontMetrics().horizontalAdvance(self.sub)
            x = (r.width() - w - gap - sub_w) / 2
            p.drawText(QRectF(x + w + gap, 1, sub_w + 2, r.height()), LEFT, self.sub)
            p.setFont(font(14, on))
            p.drawText(QRectF(x, 0, w + 2, r.height()), LEFT, self.title)
            return
        p.drawText(QRectF(0, 7, r.width(), 19), CENTER, self.title)
        p.setFont(font(12, on))
        p.drawText(QRectF(0, 26, r.width(), 17), CENTER, self.sub)


class Choice(QWidget):
    """하나만 고르는 칸 묶음. options는 (제목, 설명) 또는 '제목 (설명)' 목록."""
    changed = pyqtSignal()

    def __init__(self, options, default=0, compact=False, solid=False):
        super().__init__()
        self.options = list(options)
        row = QHBoxLayout(self)
        row.setContentsMargins(3, 3, 3, 3)
        row.setSpacing(2)
        self.group = QButtonGroup(self)
        for i, o in enumerate(self.options):
            b = Segment(*(o if isinstance(o, tuple) else split_label(o)), compact=compact, solid=solid)
            self.group.addButton(b, i)
            row.addWidget(b, 1)
        if default is not None:
            self.group.button(default).setChecked(True)
        self.group.idClicked.connect(lambda _: self.changed.emit())

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(TRACK))
        p.drawRoundedRect(QRectF(self.rect()), 9, 9)

    def index(self):
        return self.group.checkedId()

    def value(self):
        i = self.index()
        return self.options[i] if i >= 0 else None

    def select(self, i):
        self.group.button(i).click()


class CheckRow(PaintedButton):
    """여러 개 고르는 업무 한 줄."""

    def __init__(self, title, value):
        super().__init__()
        self.title, self.value_text = title, value
        self.setText(f"{title} {value}")
        self.setToolTip(title)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def sizeHint(self):
        return QSize(260, 38)

    minimumSizeHint = sizeHint

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r, on = QRectF(self.rect()), self.isChecked()
        if on or self.underMouse():
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#E6E9F8" if on else TRACK))
            p.drawRoundedRect(r, 7, 7)
        self.draw_focus(p, r, 7)
        box = QRectF(10, r.height() / 2 - 9, 18, 18)
        p.setPen(QPen(QColor(INK if on else "#9AA1B8"), 1.5))
        p.setBrush(QColor(INK if on else "white"))
        p.drawRoundedRect(box, 5, 5)
        if on:
            p.setPen(QPen(QColor("white"), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.drawPolyline(QPolygonF([QPointF(box.x() + x, box.y() + y) for x, y in ((4.6, 9.4), (7.8, 12.6), (13.4, 5.8))]))
        p.setPen(QColor(TEXT))
        p.setFont(font(14, on))
        p.drawText(r.adjusted(38, 0, -50, 0), LEFT, p.fontMetrics().elidedText(
            self.title, Qt.TextElideMode.ElideRight, int(r.width()) - 88))
        p.setPen(QColor(INK if on else MUTED))
        p.setFont(font(13, on))
        p.drawText(r.adjusted(0, 0, -12, 0), RIGHT, self.value_text)


class Highlight(QWidget):
    """형광펜으로 칠한 큰 글자."""

    def __init__(self):
        super().__init__()
        self.text, self.on = "", False
        self.setFixedHeight(58)

    def set_text(self, text, on=True):
        self.text, self.on = text, on
        self.setAccessibleName(text)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setFont(font(38 if self.on else 22, True))
        w = p.fontMetrics().horizontalAdvance(self.text)
        if self.on:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(MARKER))
            p.drawPolygon(QPolygonF([QPointF(0, 8), QPointF(w + 18, 5), QPointF(w + 15, 52), QPointF(2, 54)]))
        p.setPen(QColor(INK if self.on else INK_SOFT))
        p.drawText(QRectF(8 if self.on else 0, 4, self.width(), 50), LEFT, self.text)


class Steps(QWidget):
    """계산 단계. 각 줄은 (이름, 적용값, 누적 금액 또는 None). 누적 금액은 막대로도 보여 준다."""

    def __init__(self):
        super().__init__()
        self.rows = []

    def set_rows(self, rows):
        self.rows = rows
        self.setFixedHeight(sum(self.row_height(r) for r in rows) or 1)
        self.update()

    @staticmethod
    def row_height(row):
        return 38 if row[2] is None else 62

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, y = self.width(), 0
        top = max((r[2] for r in self.rows if r[2] is not None), default=1)
        for name, factor, total in self.rows:
            p.setPen(QPen(QColor(INK_LINE), 1))
            p.drawLine(QPointF(0, y + .5), QPointF(w, y + .5))
            p.setPen(QColor("white"))
            p.setFont(font(13, True))
            f_w = p.fontMetrics().horizontalAdvance(factor)
            p.drawText(QRectF(0, y + 9, w, 20), RIGHT, factor)
            p.setPen(QColor(INK_SOFT))
            p.setFont(font(13))
            p.drawText(QRectF(0, y + 9, w, 20), LEFT, p.fontMetrics().elidedText(
                name, Qt.TextElideMode.ElideRight, w - f_w - 10))
            if total is not None:
                p.setFont(font(12))
                p.drawText(QRectF(0, y + 32, w, 18), RIGHT, f"{total:,.0f}원")
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(INK_LINE))
                p.drawRoundedRect(QRectF(0, y + 38, w - 84, 6), 3, 3)
                p.setBrush(QColor("#8E9AF0"))
                p.drawRoundedRect(QRectF(0, y + 38, (w - 84) * total / top, 6), 3, 3)
            y += self.row_height((name, factor, total))


class Statement(QWidget):
    """오른쪽 결과 명세."""

    def __init__(self, title):
        super().__init__()
        self.setFixedWidth(332)
        box = QVBoxLayout(self)
        box.setContentsMargins(28, 30, 28, 24)
        box.setSpacing(0)
        head = QLabel(title)
        head.setFont(font(15, True))
        head.setStyleSheet("color: white;")
        self.big, self.steps, self.note = Highlight(), Steps(), QLabel()
        self.note.setWordWrap(True)
        self.note.setFont(font(13))
        self.note.setStyleSheet(f"color: {INK_SOFT};")
        box.addWidget(head)
        box.addSpacing(10)
        box.addWidget(self.big)
        box.addSpacing(18)
        box.addWidget(self.steps)
        box.addSpacing(14)
        box.addWidget(self.note)
        box.addStretch()

    def paintEvent(self, _):
        QPainter(self).fillRect(self.rect(), QColor(INK))

    def show_result(self, big, rows, note="", on=True):
        self.big.set_text(big, on)
        self.steps.set_rows(rows)
        self.note.setText(note)


def two_columns(widgets):
    w = QWidget()
    grid = QGridLayout(w)
    grid.setContentsMargins(0, 0, 0, 0)
    grid.setHorizontalSpacing(10)
    grid.setVerticalSpacing(2)
    for i, x in enumerate(widgets):
        grid.addWidget(x, i // 2, i % 2)
    grid.setColumnStretch(0, 1)
    grid.setColumnStretch(1, 1)
    return w
