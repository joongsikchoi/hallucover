# HalluCover

AI가 틀린 답을 내서 생기는 법률 전문직의 배상 위험을 보험료로 계산하는 프로그램입니다.
제4회 삼성화재 리스크관리 경진대회(2026.04 – 2026.05)에 팀으로 제안한 보험 상품의 계산 로직을 구현했습니다.

![인수 심사 화면](docs/gui.png)

왼쪽에서 조건을 고르면 오른쪽 명세에 보험료가 정해지는 과정이 한 단계씩 나옵니다.

<table><tr><td><img src="docs/gui_claim.png" alt="보상 심사 화면"></td><td><img src="docs/gui_renewal.png" alt="갱신 요율 화면"></td></tr><tr><td align="center">보상 심사</td><td align="center">갱신 요율</td></tr></table>

## 기능
- **인수 심사**: 연매출, 직군, AI를 쓰는 업무, 위험 등급으로 초기 보험료 계산
- **보상 심사**: 기록 방식, 준칙 준수 여부, 오류가 난 구간으로 전액·부분 보상과 면책 판정
- **갱신 요율**: 과거 이력과 AI 사용 습관 등 10개 항목으로 갱신 보험료 계산
- **판례 분석**: AI 오류 판례 1,171건을 유형, 국가, 시기별로 시각화 ([결과](docs/legal_cases.png))

## 실행 방법
```bash
pip install -r requirements.txt
python gui.py              # 화면으로 실행
python cli.py              # 터미널로 실행 (추가 설치 없이 가능)
python -m pytest -q        # 계산 규칙과 화면 테스트
```

## 구조
| 파일 | 내용 |
|---|---|
| `premium.py` | 보험료, 보상 판정, 갱신 배수 계산 규칙 |
| `gui.py` | PyQt6 화면 구성과 결과 계산 연결 |
| `widgets.py` | 선택 칸, 업무 체크 항목, 계산 명세 등 직접 그린 화면 부품 |
| `fonts/` | Pretendard 글꼴 (SIL Open Font License) |
| `cli.py` | 터미널 버전 |
| `analysis/` | 판례, AI 사고 건수, LegalBench 시각화 |
| `tests/` | 계산 규칙, 화면 동작, 화면과 터미널 버전의 결과가 같은지 확인 |

## 알아둘 점
- 가중치는 대회 준비 중의 값입니다. 최종 제안서의 업무 가중치는 판례 데이터로 다시 보정해 일부 다릅니다.
- 실제 보험 상품이 아니며, 계산 결과는 참고용입니다.

## 데이터
원본 데이터는 저장소에 넣지 않았습니다. 아래에서 CSV를 받아 `analysis/` 폴더에 두고 스크립트를 실행하세요.
- 판례 (`legal_cases.py`, 파일 이름에 `hallucination` 포함): [Damien Charlotin, AI Hallucination Cases](https://www.damiencharlotin.com/hallucinations/)
- AI 사고 건수 (`ai_incidents.py`): [Our World in Data](https://ourworldindata.org/grapher/annual-reported-ai-incidents-controversies)

개발 과정에서 Anthropic Claude를 보조 도구로 사용했습니다.
