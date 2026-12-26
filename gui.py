"""AI 배상책임보험 보험료 산정 화면 (PyQt6). 실행: python gui.py"""
import sys

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QFrame, QGridLayout, QGroupBox, QHBoxLayout, QLabel,
                             QMainWindow, QPushButton, QScrollArea, QTabWidget, QVBoxLayout, QWidget)

import premium as P

STYLE = """
QMainWindow, QWidget { background: #F8F9FA; color: #1E293B; font-size: 13px; }
QGroupBox { font-weight: bold; color: #475569; background: white; border: 1px solid #E2E8F0; border-radius: 6px;
            margin-top: 18px; padding: 10px; }
QGroupBox::title { subcontrol-origin: margin; left: 8px; }
QGroupBox QLabel, QGroupBox QCheckBox, QGroupBox QWidget { background: white; font-weight: normal; }
QPushButton { background: #F1F5F9; border: 1px solid #E2E8F0; border-radius: 6px; padding: 7px 12px; color: #475569; }
QPushButton:checked { background: #EFF6FF; border: 1px solid #2563EB; color: #1D4ED8; font-weight: bold; }
QTabBar::tab { padding: 10px 20px; } QTabBar::tab:selected { background: white; font-weight: bold; }
#result { background: #F0FDF4; border: 1px solid #16A34A; border-radius: 8px; }
#result QLabel { background: transparent; }
"""


class Choice(QWidget):
    """하나만 고르는 버튼 묶음."""
    changed = pyqtSignal()

    def __init__(self, options, default=0, columns=None):
        super().__init__()
        self.options = list(options)
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        self.group = QButtonGroup(self)
        columns = columns or len(self.options)
        for i, name in enumerate(self.options):
            b = QPushButton(name)
            b.setCheckable(True)
            self.group.addButton(b, i)
            grid.addWidget(b, i // columns, i % columns)
        if default is not None:
            self.group.button(default).setChecked(True)
        self.group.idClicked.connect(lambda _: self.changed.emit())

    def value(self):
        i = self.group.checkedId()
        return self.options[i] if i >= 0 else None

    def index(self):
        return self.group.checkedId()

    def select(self, i):
        self.group.button(i).click()


class Result(QFrame):
    def __init__(self, title):
        super().__init__()
        self.setObjectName("result")
        box = QVBoxLayout(self)
        box.addWidget(QLabel(title))
        self.big, self.sub = QLabel("-"), QLabel("")
        self.big.setStyleSheet("font-size: 28px; font-weight: bold;")
        self.sub.setWordWrap(True)
        box.addWidget(self.big)
        box.addWidget(self.sub)

    def show_text(self, big, sub):
        self.big.setText(big)
        self.sub.setText(sub)


class Page(QWidget):
    """스크롤되는 탭 한 장."""

    def __init__(self):
        super().__init__()
        inner = QWidget()
        self.body = QVBoxLayout(inner)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(inner)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

    def section(self, title, *widgets):
        g = QGroupBox(title)
        lay = QVBoxLayout(g)
        for w in widgets:
            lay.addWidget(w)
        self.body.addWidget(g)


def labeled(text, widget, width=150):
    w = QWidget()
    row = QHBoxLayout(w)
    row.setContentsMargins(0, 0, 0, 0)
    label = QLabel(text)
    label.setFixedWidth(width)
    row.addWidget(label)
    row.addWidget(widget, 1)
    return w


class UnderwritePage(Page):
    def __init__(self):
        super().__init__()
        self.revenue = Choice([f"{k}\n{v:,}원" for k, v in P.BASE_PREMIUM.items()], None, 4)
        self.job = Choice(P.JOB_WEIGHT)
        self.tasks = {t: QCheckBox(f"{t}  ({w}배)") for t, w in P.TASK_WEIGHT.items()}
        self.ai = Choice(P.AI_RISK, 2)
        self.skill = Choice(P.SKILL_DISCOUNT)
        self.investigating = Choice(["해당 없음", "진행 중 (+10%)"])
        self.result = Result("연간 보험료")
        self.section("1. 연매출 구간", self.revenue)
        self.section("2. 직군", self.job)
        self.section("3. AI를 쓰는 업무 (여러 개 선택)", *self.tasks.values())
        self.section("4. 조정 항목", labeled("AI 위험 등급", self.ai), labeled("무사고 가입 기간", self.skill),
                     labeled("사고 조사", self.investigating))
        self.body.addWidget(self.result)
        self.body.addStretch()
        # 화면을 모두 만든 뒤에 연결한다. 먼저 연결하면 기본값을 넣을 때 없는 위젯을 읽는다.
        for c in (self.revenue, self.job, self.ai, self.skill, self.investigating):
            c.changed.connect(self.update_result)
        for c in self.tasks.values():
            c.stateChanged.connect(self.update_result)
        self.update_result()

    def base(self):
        i = self.revenue.index()
        return list(P.BASE_PREMIUM.values())[i] if i >= 0 else None

    def update_result(self, *_):
        base, task = self.base(), P.task_weight([t for t, c in self.tasks.items() if c.isChecked()])
        if base is None or task is None:
            self.result.show_text("-", "연매출 구간과 업무를 선택하세요.")
            return
        job, ai = P.JOB_WEIGHT[self.job.value()], P.AI_RISK[self.ai.value()]
        skill, inv = P.SKILL_DISCOUNT[self.skill.value()], self.investigating.index() == 1
        price = P.initial_premium(base, job, task["final"], ai, skill, inv)
        text = f"기준 {base:,}원, 직군 {job}배, 업무 {task['final']}배, AI 위험 +{ai:.0%}, 할인 -{skill:.0%}"
        self.result.show_text(f"{price:,}원", text + (", 사고 조사 +10%" if inv else ""))


class ClaimPage(Page):
    RULES = ["AI 출력 원본 저장", "1차 검토 기록 보존", "판례·법령 원문 확인"]

    def __init__(self):
        super().__init__()
        self.track = Choice(["트랙 A: 자동 로그", "트랙 B: 직접 제출"])
        self.rules = [Choice(["준수", "미준수"]) for _ in self.RULES]
        self.zone = Choice(["AI 원문 구간", "섞인 구간", "전문직 수정 구간"])
        self.result = Result("판정 결과")
        self.section("1. 기록 방식", self.track)
        self.section("2. AI 사용 준칙", *[labeled(n, c) for n, c in zip(self.RULES, self.rules)])
        self.section("3. 오류가 난 구간 (트랙 A만 적용)", self.zone)
        self.body.addWidget(self.result)
        self.body.addStretch()
        for c in (self.track, self.zone, *self.rules):
            c.changed.connect(self.update_result)
        self.update_result()

    def update_result(self):
        a = self.track.index() == 0
        verdict = P.claim_verdict(a, [r.index() == 0 for r in self.rules], ["ai", "mixed", "human"][self.zone.index()])
        self.result.show_text(verdict, "AI 자동 감사, 48시간 안에 1차 판정" if a else "심사관 심사, 5영업일 안에 판정")


class RenewalPage(Page):
    def __init__(self, get_base):
        super().__init__()
        self.get_base = get_base
        self.choices = {n: Choice([o for o, _ in opts]) for n, opts in P.RENEWAL_FACTORS.items()}
        self.result = Result("갱신 보험료")
        items = [labeled(n, c) for n, c in self.choices.items()]
        self.section("위험 요소", *items[:6])
        self.section("업무 요소", *items[6:])
        self.body.addWidget(self.result)
        self.body.addStretch()
        for c in self.choices.values():
            c.changed.connect(self.update_result)
        self.update_result()

    def update_result(self):
        base = self.get_base()
        if base is None:
            self.result.show_text("-", "인수 심사 탭에서 연매출 구간을 먼저 선택하세요.")
            return
        mult, price = P.renewal_premium(base, [P.RENEWAL_FACTORS[n][c.index()][1] for n, c in self.choices.items()])
        self.result.show_text(f"{price:,}원", f"기준 {base:,}원 x 갱신 배수 {mult:.2f}")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("HalluCover 보험료 산정")
        self.resize(900, 820)
        self.setStyleSheet(STYLE)
        self.underwrite, self.claim = UnderwritePage(), ClaimPage()
        self.renewal = RenewalPage(self.underwrite.base)
        tabs = QTabWidget()
        for page, name in ((self.underwrite, "인수 심사"), (self.claim, "보상 심사"), (self.renewal, "갱신 요율")):
            tabs.addTab(page, name)
        tabs.currentChanged.connect(lambda i: self.renewal.update_result() if i == 2 else None)
        self.tabs = tabs
        self.setCentralWidget(tabs)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setFont(QFont("Malgun Gothic", 10))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
