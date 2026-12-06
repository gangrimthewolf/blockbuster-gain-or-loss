# 천만 영화는 다른 영화에게 득일까, 실일까

산업데이터시각화 개인 프로젝트 · 김아림

**배포 URL:** https://blockbuster-gain-or-loss-10m-movies.streamlit.app/

## 질문

1위 영화 쏠림이 심해졌다. 스크린 상한제처럼 대작을 규제하면 다른 영화 관객이 늘어날까?

## 데이터

- 영화진흥위원회 KOBIS 오픈API: 주간 박스오피스(매주 상위 10편), 영화 상세정보(국적·장르)
- 기간: 2019년, 2023년~2026년 11월 (255주). 2020~2022년은 코로나로 제외
- 전체 관객은 상위 10편 관객을 매출 점유율로 역산한 추정치 (영진위 연간 결산과 −0.8~+2.1% 차이)

## 파일

| 파일 | 내용 |
| --- | --- |
| `collect_weekly.py` | KOBIS 주간 박스오피스 수집 |
| `clean_weekly.py` | 국적·재개봉·달력 변수 추가, 주 단위 요약 |
| `eda.ipynb`, `regression.ipynb` | 탐색 분석, 회귀분석 |
| `app.py` | Streamlit 대시보드 |
| `data/` | 정리된 CSV (`weekly_clean.csv`, `weekly_summary.csv`) |

## 실행 방법

```
pip install -r requirements.txt
streamlit run app.py
```

데이터를 다시 받으려면 `.env`에 `KOBIS_KEY=발급받은키`를 넣고 `python3 collect_weekly.py` → `python3 clean_weekly.py` 순서로 실행한다.
