"""AI 배상책임보험 보험료 산정 화면 (PyQt6). 실행: python gui.py"""
import sys
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFontDatabase
from PyQt6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel, QMainWindow, QScrollArea, QStackedWidget,
                             QVBoxLayout, QWidget)

import premium as P
from widgets import INK, MUTED, TEXT, CheckRow, Choice, Statement, font, split_label, two_columns

STYLE = f"""
QMainWindow, #page {{ background: white; }}
QLabel {{ color: {TEXT}; background: transparent; }}
QScrollArea {{ border: none; background: white; }}
QScrollBar:vertical {{ width: 10px; background: white; }}
QScrollBar::handle:vertical {{ background: #C9CEDD; border-radius: 5px; min-height: 40px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
"""


def load_fonts():
    for f in (Path(__file__).resolve().parent / "fonts").glob("*.otf"):
        QFontDatabase.addApplicationFont(str(f))


def text(value, px, bold=False, color=TEXT):
    label = QLabel(value)
    label.setFont(font(px, bold))
    label.setStyleSheet(f"color: {color};")
    return label


def percent(rate):
    return "0%" if rate == 0 else f"{rate:+.0%}"


class Page(QWidget):
    """왼쪽은 입력, 오른쪽은 결과 명세."""

    def __init__(self, result_title):
        super().__init__()
        inner = QWidget()
        inner.setObjectName("page")
        self.body = QVBoxLayout(inner)
        self.body.setContentsMargins(32, 20, 28, 24)
        self.body.setSpacing(0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(inner)
        self.result = Statement(result_title)
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(scroll, 1)
        outer.addWidget(self.result)

    def section(self, title, *widgets, hint="", gap=8):
        if self.body.count():
            self.body.addSpacing(24)
        head = QHBoxLayout()
        head.setSpacing(8)
        head.addWidget(text(title, 16, True))
        if hint:
            head.addWidget(text(hint, 13, color=MUTED))
        head.addStretch()
        self.body.addLayout(head)
        self.body.addSpacing(10)
        for i, w in enumerate(widgets):
            if i:
                self.body.addSpacing(gap)
            self.body.addWidget(w)


def labeled(name, widget, width=124):
    w = QWidget()
    row = QHBoxLayout(w)
    row.setContentsMargins(0, 0, 0, 0)
    label = text(name, 14)
    label.setFixedWidth(width)
    row.addWidget(label)
    row.addWidget(widget, 1)
    return w


class UnderwritePage(Page):
    def __init__(self):
        super().__init__("연간 보험료")
        self.revenue = Choice([(k, f"{v:,}원") for k, v in P.BASE_PREMIUM.items()], None)
        self.jobs = list(P.JOB_WEIGHT.items())
        self.job = Choice([(k, f"{v}배") for k, v in self.jobs])
        self.tasks = {t: CheckRow(t, f"{w}배") for t, w in P.TASK_WEIGHT.items()}
        self.ai = Choice([(split_label(k)[0], percent(v)) for k, v in P.AI_RISK.items()], 2)
        self.skill = Choice([o if "(" in o else (o, "할인 없음") for o in P.SKILL_DISCOUNT])
        self.investigating = Choice([("해당 없음", "0%"), ("진행 중", "+10%")])
        self.section("연매출", self.revenue, hint="구간마다 기준 보험료가 다릅니다")
        self.section("직군", self.job)
        self.section("AI를 쓰는 업무", two_columns(self.tasks.values()), hint="해당하는 업무를 모두 고르세요")
        self.section("할증과 할인", labeled("AI 위험 등급", self.ai), labeled("무사고 가입 기간", self.skill),
                     labeled("사고 조사", self.investigating))
        self.body.addStretch()
        # 화면을 모두 만든 뒤에 연결한다. 먼저 연결하면 기본값을 넣을 때 없는 위젯을 읽는다.
        for c in (self.revenue, self.job, self.ai, self.skill, self.investigating):
            c.changed.connect(self.update_result)
        for c in self.tasks.values():
            c.toggled.connect(self.update_result)
        self.update_result()

    def base(self):
        i = self.revenue.index()
        return list(P.BASE_PREMIUM.items())[i] if i >= 0 else None

    def update_result(self, *_):
        base, task = self.base(), P.task_weight([t for t, c in self.tasks.items() if c.isChecked()])
        if base is None or task is None:
            missing = [n for n, x in (("연매출", base), ("업무", task)) if x is None]
            self.result.show_result("아직 계산 전", [], f"{'과 '.join(missing)}{'를' if missing[-1] == '업무' else '을'} "
                                    "고르면 보험료가 나옵니다.", on=False)
            return
        (band, amount), (job, job_w) = base, self.jobs[self.job.index()]
        ai, skill = list(P.AI_RISK.items())[self.ai.index()], list(P.SKILL_DISCOUNT.items())[self.skill.index()]
        inv = self.investigating.index() == 1
        rows, total = [(f"기준 보험료 ({band})", "", amount)], amount
        steps = [(f"직군 ({job})", f"x {job_w}", job_w), ("업무 위험도", f"x {task['final']:g}", task["final"]),
                 (f"AI 위험 ({split_label(ai[0])[0]})", percent(ai[1]), 1 + ai[1]),
                 (f"무사고 {split_label(skill[0])[0]}", percent(-skill[1]), 1 - skill[1])]
        if inv:
            steps.append(("사고 조사 진행 중", "+10%", 1.1))
        for name, factor, mult in steps:
            total *= mult
            rows.append((name, factor, total))
        price = P.initial_premium(amount, job_w, task["final"], ai[1], skill[1], inv)
        self.result.show_result(f"{price:,}원", rows, "마지막 금액을 100원 단위로 반올림합니다.")


class ClaimPage(Page):
    RULES = ["AI 출력 원본 저장", "1차 검토 기록 보존", "판례·법령 원문 확인"]
    ZONES = ["AI 원문 구간", "섞인 구간", "전문직 수정 구간"]

    def __init__(self):
        super().__init__("판정 결과")
        self.track = Choice([("트랙 A", "자동 로그"), ("트랙 B", "직접 제출")])
        self.rules = [Choice(["준수", "미준수"]) for _ in self.RULES]
        self.zone = Choice(self.ZONES)
        self.section("기록 방식", self.track)
        self.section("AI 사용 준칙", *[labeled(n, c, 150) for n, c in zip(self.RULES, self.rules)])
        self.section("오류가 난 구간", self.zone, hint="트랙 A에만 적용합니다")
        self.body.addStretch()
        for c in (self.track, self.zone, *self.rules):
            c.changed.connect(self.update_result)
        self.update_result()

    def update_result(self):
        a, kept = self.track.index() == 0, [r.index() == 0 for r in self.rules]
        self.zone.setEnabled(a)
        verdict = P.claim_verdict(a, kept, ["ai", "mixed", "human"][self.zone.index()])
        rows = [("기록 방식", "자동 로그" if a else "직접 제출", None), ("지킨 준칙", f"{sum(kept)} / {len(kept)}", None)]
        if a:
            rows.append(("오류가 난 구간", self.ZONES[self.zone.index()], None))
        rows += [("심사", "AI 자동 감사" if a else "심사관 심사", None), ("판정 기한", "48시간 (1차)" if a else "5영업일", None)]
        self.result.show_result(verdict, rows)


class RenewalPage(Page):
    def __init__(self, get_base):
        super().__init__("갱신 보험료")
        self.get_base = get_base
        self.choices = {n: Choice([(o, percent(r)) for o, r in opts], compact=True) for n, opts in P.RENEWAL_FACTORS.items()}
        items = [labeled(n, c, 142) for n, c in self.choices.items()]
        self.section("위험 요소", *items[:6], gap=6)
        self.section("업무 요소", *items[6:], gap=6)
        self.body.addStretch()
        for c in self.choices.values():
            c.changed.connect(self.update_result)
        self.update_result()

    def update_result(self):
        base = self.get_base()
        if base is None:
            self.result.show_result("아직 계산 전", [], "인수 심사에서 연매출을 먼저 고르세요.", on=False)
            return
        band, amount = base
        picked = [(n, P.RENEWAL_FACTORS[n][c.index()]) for n, c in self.choices.items()]
        mult, price = P.renewal_premium(amount, [rate for _, (_, rate) in picked])
        rows = [(f"기준 보험료 ({band})", f"{amount:,}원", None)]
        rows += [(n, percent(rate), None) for n, (_, rate) in picked if rate]
        rows.append(("갱신 배수", f"x {mult:.2f}", None))
        self.result.show_result(f"{price:,}원", rows, "0%인 항목은 명세에 나오지 않습니다.")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("HalluCover 보험료 산정")
        self.resize(1120, 772)
        self.setMinimumSize(1110, 600)
        self.setStyleSheet(STYLE)
        self.underwrite, self.claim = UnderwritePage(), ClaimPage()
        self.renewal = RenewalPage(self.underwrite.base)
        self.pages = QStackedWidget()
        for page in (self.underwrite, self.claim, self.renewal):
            self.pages.addWidget(page)
        self.nav = Choice(["인수 심사", "보상 심사", "갱신 요율"], solid=True)
        self.nav.setFixedWidth(330)
        self.nav.changed.connect(self.change_page)

        header = QWidget()
        bar = QHBoxLayout(header)
        bar.setContentsMargins(32, 14, 28, 14)
        bar.addWidget(text("HalluCover", 21, True, INK))
        bar.addSpacing(6)
        bar.addWidget(text("AI 배상책임보험 산정", 14, color=MUTED))
        bar.addStretch()
        bar.addWidget(self.nav)
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet("background: #D9DDE8;")

        root = QWidget()
        root.setObjectName("page")
        box = QVBoxLayout(root)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(0)
        box.addWidget(header)
        box.addWidget(line)
        box.addWidget(self.pages, 1)
        self.setCentralWidget(root)

    def change_page(self):
        self.pages.setCurrentIndex(self.nav.index())
        self.renewal.update_result()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    load_fonts()
    app.setFont(font(14))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
