import os
import sys

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
QtWidgets = pytest.importorskip("PyQt6.QtWidgets")
import gui


@pytest.fixture(scope="module")
def window():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    w = gui.MainWindow()
    yield w
    w.close()
    app.processEvents()


def test_example_through_screen(window):
    u = window.underwrite
    assert not u.result.big.on
    u.revenue.select(2)
    tasks = list(u.tasks.values())
    tasks[0].click()
    tasks[4].click()
    u.skill.select(1)
    assert u.result.big.text == "383,500원"
    assert round(u.result.steps.rows[-1][2] / 100) * 100 == 383_500


def test_claim_screen(window):
    c = window.claim
    assert c.result.big.text == "전액 보상"
    c.track.select(1)
    assert c.result.big.text == "부분 보상 (상한)"
    assert not c.zone.isEnabled()


def test_renewal_uses_selected_revenue(window):
    window.underwrite.revenue.select(2)
    window.nav.select(2)
    assert window.pages.currentIndex() == 2
    window.renewal.choices["과거 클레임 이력"].select(1)
    assert window.renewal.result.big.text == "285,500원"
