"""천만 영화는 다른 영화에게 득일까, 실일까 - KOBIS 주간 박스오피스 대시보드

실행: streamlit run app.py
데이터: data/weekly_summary.csv, data/weekly_clean.csv (clean_weekly.py 결과)
포스터: assets/posters/*.jpg, assets/posters/posters.json (KOBIS 영화명 → 파일)

구성: 결론 → 분석 결과 4개(카드) → 근거 01~05
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import statsmodels.formula.api as smf
import streamlit as st

st.set_page_config(page_title="천만 영화는 다른 영화에게 득일까, 실일까", page_icon="🎬", layout="wide")

HERE = Path(__file__).parent  # app.py 위치 기준 경로 (배포 서버에서도 똑같이 찾게)
YEARS = [2019, 2023, 2024, 2025, 2026]
CONTROLS = "C(month) + is_holiday + is_public_holiday + is_christmas"

# 색: 분홍 = 대작(1위), 민트 = 다른 영화
PINK, PINK_T = "#EC4E8C", "#F7B3CD"
MINT, MINT_TXT = "#3FCB8E", "#1F9E68"
INK, MUTED, GRAY, BG = "#2B2326", "#8E8580", "#DDD6CC", "#F2EEE8"
FONT = "Pretendard, 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif"
PLOT_CFG = {"displayModeBar": False}


def rgba(hex_color, a):
    h = hex_color.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})"


# ---------------- 스타일 (폰트, 제목, 숫자 카드) ----------------
st.markdown(f"""
<link href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css" rel="stylesheet">
<style>
html, body, .stApp, .stApp *:not([data-testid="stIconMaterial"]):not(.material-symbols-rounded) {{ font-family: {FONT}; }}
.stApp {{ background: {BG}; color: {INK}; word-break: keep-all; }}
.block-container {{ max-width: 1180px; padding-top: 2.2rem; padding-bottom: 4rem; }}
header[data-testid="stHeader"] {{ background: transparent; }}

.tag {{ font-size: 12px; font-weight: 700; letter-spacing: .12em; border-top: 2px solid {INK}; padding-top: 10px; }}
.h1 {{ font-family: {FONT}; font-weight: 800; color: #D93A72; font-size: clamp(36px, 5vw, 54px); line-height: 1.15;
       margin: 18px 0 12px; letter-spacing: -.02em; font-weight: 700; }}
.lede {{ font-size: 17px; color: #5A524C; line-height: 1.65; max-width: 900px; margin-bottom: 8px; }}
.kpis {{ display: grid; grid-template-columns: repeat(4, 1fr); border-top: 2px solid {INK};
         border-bottom: 1px solid #CFC6BA; margin: 10px 0 8px; }}
.kpi {{ padding: 20px 22px 18px; border-left: 1px solid #CFC6BA; display: flex; flex-direction: column; }}
.kpi:first-child {{ border-left: none; padding-left: 0; }}
.kpi .k {{ font-size: 12px; font-weight: 700; color: {PINK}; letter-spacing: .08em; margin-bottom: 8px; }}
.kpi .n {{ font-size: 36px; font-weight: 800; letter-spacing: -.02em; line-height: 1.1; }}
.kpi .l {{ font-size: 13px; color: {MUTED}; margin-top: 6px; line-height: 1.45; flex: 1; }}
.kpi a.go {{ font-size: 12px; font-weight: 700; color: {INK}; text-decoration: none; margin-top: 12px;
             border-bottom: 1px solid {INK}; align-self: flex-start; }}
.kpi a.go:hover {{ color: {PINK}; border-color: {PINK}; }}
@media (max-width: 760px) {{ .kpis {{ grid-template-columns: repeat(2, 1fr); }}
  .kpi:nth-child(3) {{ border-left: none; padding-left: 0; }} }}
.sec {{ border-top: 2px solid {INK}; margin-top: 44px; padding-top: 26px; scroll-margin-top: 60px; }}
.num {{ font-size: 13px; font-weight: 700; color: {PINK}; letter-spacing: .08em; }}
.h2 {{ font-family: {FONT}; font-size: clamp(24px, 3vw, 30px); font-weight: 700;
       margin: 8px 0 6px; letter-spacing: -.01em; line-height: 1.3; }}
.sub {{ font-size: 15px; color: {MUTED}; margin-bottom: 14px; }}
.note {{ font-size: 14px; color: #5A524C; line-height: 1.7; border-left: 3px solid {PINK}; padding: 4px 0 4px 16px; }}
.note b {{ color: {INK}; }}
.legend {{ font-size: 13px; color: {MUTED}; display: flex; flex-wrap: wrap; gap: 18px; margin-top: 4px; }}
.dot {{ display: inline-block; width: 10px; height: 10px; margin-right: 6px; vertical-align: 0; }}
.pill {{ display: inline-block; font-size: 13px; padding: 4px 10px; border: 1px solid #CFC6BA; color: #5A524C;
         margin: 0 8px 8px 0; background: #F7F4EF; }}
.pill b {{ color: {INK}; }}
.ft {{ font-size: 13px; font-weight: 700; margin-top: 6px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.fm {{ font-size: 11px; color: {MUTED}; }}
.fa {{ font-size: 12px; font-weight: 700; color: {PINK}; margin-bottom: 4px; }}
.policy {{ background: {INK}; color: #F2EEE8; padding: 28px 32px; margin-top: 18px; }}
.policy .k {{ font-size: 12px; letter-spacing: .12em; color: {PINK_T}; font-weight: 700; }}
.policy .t {{ font-family: {FONT}; font-size: clamp(22px, 2.6vw, 28px); font-weight: 700; margin: 8px 0 10px; line-height: 1.35; }}
.policy .q {{ font-size: 17px; color: #FFFFFF; margin: 10px 0 18px; padding-bottom: 16px; border-bottom: 1px solid #4A4044; }}
.policy .s {{ color: #DCD4CA; font-size: 16px; line-height: 1.7; }}
.bridge {{ margin-top: 26px; font-size: 15px; line-height: 1.7; background: #FFFFFF; border: 1px solid #E6E0D7; padding: 16px 20px; }}
.bridge b {{ color: {PINK}; }}
.policy .s b {{ color: #FFFFFF; }}
.policy .lim {{ margin-top: 20px; padding-top: 16px; border-top: 1px solid #4A4044; font-size: 13px; color: #B9B0A5; line-height: 1.8; }}
.policy .lim b {{ color: #DCD4CA; margin-right: 4px; }}
.policy li {{ color: #DCD4CA; font-size: 15px; line-height: 1.7; }}
.ev {{ margin-top: 64px; font-size: 13px; font-weight: 700; letter-spacing: .12em; color: {MUTED}; }}
.foot {{ font-size: 12px; color: {MUTED}; margin-top: 30px; line-height: 1.7; }}
div[data-testid="stImage"] img {{ border-radius: 0; }}
div[data-testid="stExpander"] details {{ border-radius: 0; border-color: #CFC6BA; background: #F7F4EF; }}
.st-key-scatter_box {{ background: #FFFFFF; border: 1px solid #E6E0D7; padding: 28px 32px 42px !important; border-radius: 10px;
  max-width: 880px; margin-top: 24px; }}
button[data-variant="segmented_control"] {{ border-radius: 0 !important; padding: 6px 18px; }}
button[data-variant="segmented_control"][aria-checked="true"],
button[data-variant="segmented_control"][aria-checked="true"] * {{ background: {PINK} !important; color: #fff !important;
  border-color: {PINK} !important; }}
.case-head {{ margin-top: 22px; font-size: 15px; display: flex; gap: 12px; align-items: baseline; flex-wrap: wrap; }}
.case-head span {{ font-size: 12px; color: {MUTED}; }}
.case-stats {{ display: grid; grid-template-columns: repeat(4, 1fr); border-top: 1px solid {INK};
               border-bottom: 1px solid #CFC6BA; margin: 10px 0 80px; }}
.cs {{ padding: 14px 18px 12px; border-left: 1px solid #CFC6BA; }} .cs:first-child {{ border-left: none; padding-left: 0; }}
.cv {{ font-size: 26px; font-weight: 800; letter-spacing: -.01em; line-height: 1.15; }}
.cl {{ font-size: 12px; color: {MUTED}; margin-top: 4px; line-height: 1.45; }}
@media (max-width: 760px) {{ .case-stats {{ grid-template-columns: repeat(2, 1fr); }}
  .cs:nth-child(3) {{ border-left: none; padding-left: 0; }} }}
.hoverlayer .axistext {{ display: none; }}  /* x 모드에서 가로축에 뜨는 라벨 숨김 */
.stButton button {{ border-radius: 0; font-size: 12px; padding: 2px 6px; min-height: 30px; }}
</style>
""", unsafe_allow_html=True)


def section(num, title, sub):
    # id를 달아 두면 위 결과 카드의 "근거 보기"를 눌렀을 때 이 섹션으로 내려온다
    st.markdown(f'<div class="sec" id="sec-{num[:2]}"><div class="num">{num}</div><div class="h2">{title}</div>'
                f'<div class="sub">{sub}</div></div>', unsafe_allow_html=True)


def base_layout(fig, height, **kw):
    kw.setdefault("showlegend", False)
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(family=FONT, color=INK, size=13), **kw)
    return fig


# ---------------- 데이터 ----------------
@st.cache_data
def load():
    s = pd.read_csv(HERE / "data" / "weekly_summary.csv", parse_dates=["weekEnd"])
    d = pd.read_csv(HERE / "data" / "weekly_clean.csv", parse_dates=["weekEnd", "openDt"])
    for c in ["total_aud_est", "top1_aud", "others_aud"]:
        s[c + "_만"] = s[c] / 1e4
    for c in ["is_holiday", "is_public_holiday", "is_christmas"]:
        s[c] = s[c].astype(int)
    posters = json.loads((HERE / "assets" / "posters" / "posters.json").read_text(encoding="utf-8"))
    return s, d, posters


@st.cache_data
def film_sizes(d):
    """개봉 연도별 영화 최종 관객 규모 (재개봉·특별상영 제외)"""
    f = d[~d["is_rerelease"] & ~d["is_event"]].groupby("movieCd").agg(
        movieNm=("movieNm", "first"), openDt=("openDt", "first"), final_aud=("audiAcc", "max"),
        is_korean=("is_korean", "first"), nation=("nation", "first"))
    f = f[f["openDt"].dt.year.isin(YEARS)]
    f["open_year"] = f["openDt"].dt.year
    f["규모"] = pd.cut(f["final_aud"], [0, 1e6, 5e6, 1e7, 1e9],
                     labels=["100만 미만", "100~500만 (허리)", "500~1000만", "1000만 이상"])
    return f


def regress(s, controls=True):
    """나머지 관객 = a + b × 1위 관객 (+ 통제). HAC 표준오차."""
    rhs = (CONTROLS + (" + C(year)" if s["year"].nunique() > 1 else "")) if controls else "1"
    m = smf.ols(f"others_aud_만 ~ top1_aud_만 + {rhs}", s).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    b, (lo, hi) = m.params["top1_aud_만"], m.conf_int().loc["top1_aud_만"]
    if controls:
        # 통제변수 효과를 뺀 값끼리 그리면 기울기가 정확히 b가 된다 (부분회귀 그림)
        x = smf.ols(f"top1_aud_만 ~ {rhs}", s).fit().resid + s["top1_aud_만"].mean()
        y = smf.ols(f"others_aud_만 ~ {rhs}", s).fit().resid + s["others_aud_만"].mean()
    else:
        x, y = s["top1_aud_만"], s["others_aud_만"]
    return b, lo, hi, m.pvalues["top1_aud_만"], x, y


def window(s, d, name, before=4, after=8):
    """대작 개봉 전 4주 ~ 후 8주. 관객을 대작 / 그 주 다른 1위 / 나머지로 나눈다."""
    f = d[d["movieNm"] == name]
    od = f["openDt"].dropna().iloc[0]
    first = od + pd.Timedelta(days=6 - od.weekday())  # 개봉일이 속한 주의 일요일
    w = pd.DataFrame({"weekEnd": pd.date_range(first - pd.Timedelta(weeks=before),
                                               first + pd.Timedelta(weeks=after), freq="7D")})
    w["rel_week"] = range(-before, after + 1)
    w = w.merge(f[["weekEnd", "audiCnt"]], on="weekEnd", how="left").fillna({"audiCnt": 0})
    w = w.merge(s[["weekEnd", "total_aud_est", "top1_name", "top1_aud"]], on="weekEnd", how="inner")
    w["other_top1"] = np.where(w["top1_name"] == name, 0, w["top1_aud"])
    w["rest"] = w["total_aud_est"] - w["audiCnt"] - w["other_top1"]
    for c in ["audiCnt", "other_top1", "rest", "total_aud_est"]:
        w[c] = w[c] / 1e4
    return w, od


def peak_stats(win):
    """이 영화를 가장 많이 본 주(정점)에 1위가 아닌 영화들이 얼마나 변했고, 언제 돌아왔나"""
    base = win.loc[win["rel_week"] < 0, "rest"].mean()
    pk = win.loc[win["audiCnt"].idxmax()]
    pr = int(pk["rel_week"])
    if pk["rest"] >= base:
        rec = 0
    else:
        hit = win.loc[(win["rel_week"] > pr) & (win["rest"] >= base), "rel_week"]
        rec = int(hit.iloc[0]) - pr if len(hit) else None
    return pr, pk["rest"] / base - 1, rec


@st.cache_data
def all_peaks(names):
    return {n: peak_stats(window(s_all, d_all, n)[0]) for n in names}


s_all, d_all, POSTERS = load()
LAST_WEEK = s_all["weekEnd"].max()
sizes_all = film_sizes(d_all)

years = YEARS  # 2020~2022년은 코로나로 극장 상황이 비정상이라 수집하지 않았다
s = s_all[s_all["year"].isin(years)].copy()
d = d_all[d_all["year"].isin(years)].copy()
sizes = sizes_all[sizes_all["open_year"].isin(years)]

# ---------------- 공통 계산 (맨 위 결론·결과 카드에 쓰려고 먼저 계산) ----------------
share = s.groupby("year")[["top1_share", "top3_share"]].mean()
# 02 잠식
b, lo, hi, p, _, _ = regress(s)
# 03 사례: 천만 영화 11편의 정점 주
big = sizes_all[sizes_all["final_aud"] >= 1e7].sort_values("final_aud", ascending=False)
big = big[big["movieNm"].isin(POSTERS)]
peaks = all_peaks(tuple(big["movieNm"]))
pk_df = pd.DataFrame([(n, *v) for n, v in peaks.items()], columns=["film", "pr", "chg", "rec"])
pk_df = pk_df.assign(g=(pk_df["pr"] > 0).astype(int)).sort_values(["g", "chg"]).reset_index(drop=True)
g0, g1 = pk_df[pk_df["pr"] == 0], pk_df[pk_df["pr"] > 0]
# 04 상영
g = d.groupby("weekEnd")
d["aud_sh"] = d["audiCnt"] / g["audiCnt"].transform("sum")
d["show_sh"] = d["showCnt"] / g["showCnt"].transform("sum")
gap = d.groupby("rank")[["aud_sh", "show_sh"]].mean()
gap1 = (gap.loc[1, "show_sh"] - gap.loc[1, "aud_sh"]) * 100
# 05 반전
yr = s.groupby("year")[["top1_aud_만", "others_aud_만"]].mean()
later = [y for y in years if y != 2019]
d1 = yr.loc[later, "top1_aud_만"].mean() / yr.loc[2019, "top1_aud_만"] - 1
d2 = yr.loc[later, "others_aud_만"].mean() / yr.loc[2019, "others_aud_만"] - 1
mid = sizes[sizes["규모"] == "100~500만 (허리)"]
mid_n = mid.groupby("open_year").size().reindex(years, fill_value=0)
mid_kr = mid[mid["is_korean"] == True].groupby("open_year").size().reindex(years, fill_value=0)
full_years = [y for y in years if y < LAST_WEEK.year] or years  # 진행 중인 해는 편수 비교에서 뺀다
full_n = [y for y in full_years if y != 2019]
kr_txt = f"{mid_kr[full_n].min()}~{mid_kr[full_n].max()}" if len(full_n) > 1 else f"{mid_kr[full_n[0]]}" if full_n else ""

last = years[-1]

# ---------------- 헤더 ----------------
st.markdown(f"""
<div class="tag">KOBIS 주간 박스오피스 · 2019, 2023–{LAST_WEEK:%Y.%m} · {len(s_all)}주</div>
<div class="h1">천만 영화는<br>다른 영화에게 득일까, 실일까</div>
<div class="lede">극장은 줄고 관객은 소수 대작에 몰린다. 그래서 스크린 상한제처럼 대작을 규제하자는 말이 나온다.<br>
대작을 막으면 다른 영화가 살아날까? {len(s_all)}주의 박스오피스로 확인했다.</div>
""", unsafe_allow_html=True)

# ---------------- 결론 ----------------
st.markdown(f"""
<div class="policy">
  <div class="k">질문</div>
  <div class="q">1위 영화 쏠림이 심해졌다. 그럼 스크린 상한제가 필요할까?</div>
  <div class="k">결론</div>
  <div class="t">대작을 막아도 다른 영화가 살아나는 효과는 작고 짧다</div>
  <div class="s">쏠림은 극장이 상영을 몰아줘서가 아니라 <b>관객이 골라서</b> 생겼다.
  그래서 상영을 묶어도 다른 영화로 갈 관객이 적다.<br>
  줄어든 건 <b>극장 시장 전체</b>이고, 그 안에서 더 크게 줄어든 <b>중간급 한국영화</b>를 들여다봐야 한다.</div>
  <div class="lim"><b>데이터의 한계</b>
  · 상관관계 분석이라 상한제를 실제로 했을 때의 효과를 직접 보여주진 못한다
  · KOBIS는 상위 10편만 줘서 전체 관객은 매출 점유율로 역산한 추정치다 (영화별 티켓 가격이 비슷하다는 가정).
  영진위 연간 결산과 비교해 오차가 1% 안팎이라 분석에 사용했다
  · 상영 점유율은 상위 10편 안에서 계산해, 절대 스크린 수(독과점)는 따로 봐야 한다
  · 2020~2022년은 코로나로 제외했고, {LAST_WEEK.year}년은 {LAST_WEEK:%m월 %d일} 주까지다</div>
</div>
""", unsafe_allow_html=True)

# ---------------- 분석 결과 4개 (각 카드 → 아래 근거 섹션) ----------------
rec_max = g0["rec"].dropna().max()
rec_n = f"{int(rec_max)}주 안" if pd.notna(rec_max) else "—"
st.markdown(f"""
<div class="kpis" style="margin-top:22px">
  <div class="kpi"><div class="k">결과 1 · 쏠림은 관객 선택</div>
    <div class="n">{gap1:+.1f}%p</div>
    <div class="l">1위 영화의 상영 점유율 −<br>관객 점유율<br>(수요보다 상영을 덜 받음)</div>
    <a class="go" href="#sec-02">근거 02 ↓</a></div>
  <div class="kpi"><div class="k">결과 2 · 돌려받을 관객이 적다</div>
    <div class="n" style="color:{PINK}">{10 * b:+.1f}만</div>
    <div class="l">1위가 10만 명 더 모을 때<br>다른 영화 관객 변화<br>(전체 시장은 {10 * (1 + b):+.1f}만)</div>
    <a class="go" href="#sec-03">근거 03 ↓</a></div>
  <div class="kpi"><div class="k">결과 3 · 영향이 짧다</div>
    <div class="n" style="color:{MINT_TXT}">{rec_n}</div>
    <div class="l">천만 영화 개봉 주에 줄었던<br>다른 영화 관객이<br>개봉 전 수준으로 회복</div>
    <a class="go" href="#sec-04">근거 04 ↓</a></div>
  <div class="kpi"><div class="k">결과 4 · 진짜 변화</div>
    <div class="n">{mid_kr[2019]} → {kr_txt}편</div>
    <div class="l">중간급(최종 100~500만) 한국영화<br>2019년 → 이후 연간 개봉<br>(시장 전체는 {d2:+.0%})</div>
    <a class="go" href="#sec-05">근거 05 ↓</a></div>
</div>
<div class="ev">근거 · 위 결과가 나온 분석</div>
""", unsafe_allow_html=True)

# ---------------- ① 쏠림 (배경) ----------------
wy = st.session_state.get("waffle_year", last) if st.session_state.get("waffle_year") in years else last
cr1, cr3 = share.loc[wy, "top1_share"], share.loc[wy, "top3_share"]
section("01 · 현상", f"{wy}년, 관객 100명 중 {round(cr1 * 100)}명이 1위 영화를 봤다",
        "주 평균 관객 점유율 · 쏠림이 심해지니 대작 규제 이야기가 나온다")
wy = st.radio("점으로 볼 연도", years, index=years.index(wy), horizontal=True, key="waffle_year",
              label_visibility="collapsed")
c1, c2 = st.columns([1, 1.9], gap="large")
with c1:
    n1, n3 = round(cr1 * 100), round(cr3 * 100)
    i = np.arange(100)
    kind = np.where(i < n1, "1위 영화", np.where(i < n3, "2~3위", "나머지"))
    color = np.where(i < n1, rgba(PINK, .9), np.where(i < n3, rgba(PINK, .35), rgba(GRAY, .8)))
    fig = go.Figure(go.Scatter(x=i % 10, y=-(i // 10), mode="markers", text=kind,
                               marker=dict(symbol="square", size=22, color=color),
                               hovertemplate="%{text}<extra></extra>"))
    base_layout(fig, 290, xaxis=dict(visible=False, range=[-0.6, 9.6]),
                yaxis=dict(visible=False, range=[-9.6, 0.6], scaleanchor="x"))
    st.plotly_chart(fig, config=PLOT_CFG, width="stretch")
    st.markdown(f'<div class="legend"><span><i class="dot" style="background:{PINK}"></i>1위</span>'
                f'<span><i class="dot" style="background:{PINK_T}"></i>2~3위</span>'
                f'<span><i class="dot" style="background:{GRAY}"></i>나머지</span></div>', unsafe_allow_html=True)
with c2:
    fig = go.Figure()
    ys = [f"{y}년" for y in years]
    hl = [y == wy for y in years]
    for vals, a_on, a_off, col, nm in [
        (share["top1_share"], 1, .14, PINK, "1위 영화"),
        (share["top3_share"] - share["top1_share"], .45, .07, PINK, "2~3위"),
        (1 - share["top3_share"], .9, .3, GRAY, "나머지")]:
        fig.add_bar(y=ys, x=vals.loc[years], orientation="h", name=nm,
                    marker=dict(color=[rgba(col, a_on if h else a_off) for h in hl], line=dict(width=1.5, color=BG)),
                    hovertemplate=nm + " %{x:.1%}<extra></extra>")
    for y, v, h in zip(ys, share.loc[years, "top1_share"], hl):
        fig.add_annotation(x=0.012, y=y, text=f"<b>{v:.1%}</b>", showarrow=False, xanchor="left",
                           font=dict(color="#fff" if h else "#B5ACA2", size=14 if h else 13))
    base_layout(fig, 60 + 52 * len(years), barmode="stack", bargap=0.38,
                xaxis=dict(visible=False, range=[0, 1]),
                yaxis=dict(autorange="reversed", tickfont=dict(size=15), ticks=""))
    st.plotly_chart(fig, config=PLOT_CFG, width="stretch")
st.markdown('<div class="bridge">쏠림이 있다고 바로 상한제가 답이 되진 않는다. 상한제는 <b>상영</b>을 묶는 정책이다. '
            '그러니 먼저 볼 것은 <b>쏠림이 상영 때문에 생겼는지</b>다. → 02</div>', unsafe_allow_html=True)

# ---------------- ② 상영 (쏠림의 원인) ----------------
section("02 · 원인", "쏠림은 상영을 몰아줘서가 아니라 관객이 골라서 생겼다",
        "상위 10편 안에서 순위별 평균 · 1위 영화는 관객 점유율보다 상영 점유율이 낮다")
open1 = d[(d["rank"] == 1) & (d["weeks_since_open"] == 1)]
gap_open = (open1["show_sh"] - open1["aud_sh"]).mean() * 100
c1, c2 = st.columns([1.8, 1], gap="large")
with c1:
    gg = gap.loc[1:6]
    fig = go.Figure()
    for r, row in gg.iterrows():
        h = r == 1
        fig.add_scatter(x=[row["aud_sh"], row["show_sh"]], y=[f"{r}위"] * 2, mode="lines",
                        line=dict(color=PINK if h else GRAY, width=3 if h else 1.5), hoverinfo="skip")
    fig.add_scatter(x=gg["aud_sh"], y=[f"{r}위" for r in gg.index], mode="markers", name="관객 점유율",
                    marker=dict(symbol="square", size=13, color=INK), hovertemplate="관객 %{x:.1%}<extra></extra>")
    fig.add_scatter(x=gg["show_sh"], y=[f"{r}위" for r in gg.index], mode="markers", name="상영 점유율",
                    marker=dict(symbol="square", size=13, color=MINT), hovertemplate="상영 %{x:.1%}<extra></extra>")
    fig.add_annotation(x=gg.loc[1].mean(), y="1위", text=f"<b>{gap1:+.1f}%p</b>", showarrow=False, yshift=18,
                       font=dict(color=PINK, size=14))
    base_layout(fig, 320, xaxis=dict(tickformat=".0%", range=[0, max(.5, gg.max().max() + .03)], gridcolor="#E4DED5"),
                yaxis=dict(autorange="reversed", tickfont=dict(size=14)))
    st.plotly_chart(fig, config=PLOT_CFG, width="stretch")
with c2:
    st.markdown(f"""<div class="legend" style="flex-direction:column;gap:10px;margin:30px 0 18px">
<span><i class="dot" style="background:{INK}"></i>관객 점유율</span>
<span><i class="dot" style="background:{MINT}"></i>상영 점유율</span></div>
<div class="note">1위 영화는 관객의 {gap.loc[1, 'aud_sh']:.0%}를 가져갔지만 상영은 {gap.loc[1, 'show_sh']:.0%}만 받았다.
개봉 첫 주에는 차이가 <b>{gap_open:+.1f}%p</b>로 더 커진다. 극장이 상영을 몰아준 게 아니라, 틀 때마다 좌석이 찼다.<br><br>
<b>상한제와 연결하면:</b> 1위 영화는 이미 수요보다 적게 상영됐다. 상영을 더 묶으면 그 영화를 보려던 관객의 좌석이 줄어드는데,
그 관객이 다른 영화로 갈지는 03에서 본다.<br><br>
<span style="color:{MUTED};font-size:12px">상위 10편 안에서 계산. 상영 횟수가 절대적으로 많다는 비판(독과점)과
수요보다 많이 줬다는 비판(몰아주기)은 다른 문제다.</span></div>""", unsafe_allow_html=True)

# ---------------- ③ 잠식 ----------------
section("03 · 잠식", f"대작이 10만 명을 더 모을 때, 다른 영화에서 줄어든 건 {abs(10 * b):.1f}만 명뿐",
        f"계절·연도·명절을 통제한 회귀 결과 · 나머지 {10 * (1 + b):.1f}만 명은 대작이 새로 데려온 관객이라, 막아도 다른 영화가 돌려받을 몫이 작다")
cut = s["top1_aud_만"].quantile(0.95)
n_big = int((s["top1_aud_만"] > cut).sum())
drop_big = st.checkbox(f"초대형 흥행 주 제외 (1위 관객 상위 5%, {cut:.0f}만 명 초과 {n_big}주)",
                       help="잠식이 일부 초대형 흥행 주 때문인지 확인한다.")
s_reg = s[s["top1_aud_만"] <= cut] if drop_big else s
bw, lw, hw, pw, _, _ = regress(s_reg)
c1, c2 = st.columns([1.7, 1], gap="large")
with c1:
    oth, tot = 10 * bw, 10 * (1 + bw)
    fig = go.Figure()
    fig.add_bar(x=["1위 영화"], y=[10], base=[0], marker_color=rgba(PINK, .85), width=0.55)
    fig.add_bar(x=["다른 영화"], y=[abs(oth)], base=[min(10, 10 + oth)], marker_color=rgba(MINT, .85), width=0.55)
    fig.add_bar(x=["전체 시장"], y=[tot], base=[0], marker_color=rgba(INK, .85), width=0.55)
    for x0, x1, yv in [(0.275, 0.725, 10), (1.275, 1.725, tot)]:
        fig.add_shape(type="line", x0=x0, x1=x1, y0=yv, y1=yv, line=dict(color=MUTED, dash="dot", width=1))
    for x, yv, t, col in [("1위 영화", 10, "+10만", INK), ("다른 영화", max(10, 10 + oth), f"{oth:+.1f}만", MINT_TXT),
                          ("전체 시장", tot, f"{tot:+.1f}만", INK)]:
        fig.add_annotation(x=x, y=yv, text=f"<b>{t}</b>", showarrow=False, yshift=18, font=dict(size=22, color=col))
    base_layout(fig, 330, barmode="overlay", yaxis=dict(visible=False, range=[0, 12.8]),
                xaxis=dict(tickfont=dict(size=14, color=MUTED), showline=True, linecolor=GRAY, linewidth=1.5))
    st.plotly_chart(fig, config=PLOT_CFG, width="stretch")
with c2:
    sig = (f"통계적으로 유의 (p = {pw:.4f})" if pw < 0.05
           else f"<b style='color:{PINK}'>유의하지 않음</b> (p = {pw:.2f}): 이 주들만으로는 잠식이 있다고 말하기 어렵다")
    if drop_big:
        msg = (f"초대형 흥행 {n_big}주를 빼면 잠식이 약해진다. 잠식은 평소엔 거의 없고 "
               f"<b>엔드게임·범죄도시4 같은 초대형 흥행 주</b>에 몰려 있다. 04에서 확인.")
    elif bw < 0:
        msg = ("다른 영화 관객을 <b>조금</b> 가져가지만 그보다 훨씬 많은 새 관객을 데려온다. "
               "위 체크박스로 초대형 흥행 주를 빼 보면 잠식이 어디서 오는지 보인다.")
    else:
        msg = "선택한 연도에서는 1위가 잘될 때 다른 영화도 같이 늘었다. 잠식이 보이지 않는다."
    st.markdown(f"""<div class="note"><b>잠식 계수 b = {bw:.3f}</b><br>
95% 구간 {lw:.2f} ~ {hw:.2f} · {len(s_reg)}주<br>{sig}<br><br>{msg}<br><br>
<span style="color:{MUTED};font-size:12px">b: 1위 관객 1명이 늘 때 다른 영화 관객 변화. 0보다 작으면 잠식,
-1이면 1위가 는 만큼 다른 영화가 줄어든다는 뜻.</span></div>""", unsafe_allow_html=True)

with st.container(key="scatter_box"):
    head = st.empty()  # 토글 값에 따라 제목이 바뀌어서 자리만 먼저 잡아둔다
    ctrl = st.toggle("계절·연도·명절 효과 통제", value=True, help="끄면 방학·명절에 다 같이 관객이 느는 효과가 섞인다")
    b2, _, _, _, x, y = regress(s, ctrl)
    line_col = PINK if b2 < 0 else MINT_TXT
    head.markdown(f'<div style="font-weight:700;font-size:20px;line-height:1.3">'
                  f'{"계절·연도·명절 통제 후" if ctrl else "통제 전"} 기울기</div>'
                  f'<div style="font-weight:800;font-size:34px;letter-spacing:-.01em;line-height:1.2;margin:10px 0 8px;'
                  f'color:{line_col}">b = {b2:+.3f}</div>', unsafe_allow_html=True)
    big_wk = s["top1_aud_만"] > cut
    pts = go.Figure()
    for mask, col, nm in [(~big_wk, rgba(INK, .3), "보통 주"), (big_wk, rgba(PINK, .9), "초대형 흥행 주")]:
        pts.add_scatter(x=x[mask], y=y[mask], mode="markers", name=nm, marker=dict(size=8, color=col),
                        text=s.loc[mask, "top1_name"] + " · " + s.loc[mask, "weekEnd"].dt.strftime("%Y-%m-%d"),
                        hovertemplate="%{text}<br>1위 %{x:.0f}만 · 다른 영화 %{y:.0f}만<extra></extra>")
    xs = np.linspace(x.min(), x.max(), 50)
    pts.add_scatter(x=xs, y=y.mean() + b2 * (xs - x.mean()), mode="lines", line=dict(color=line_col, width=3),
                    hoverinfo="skip")
    span = x.max() - x.min()
    lab = " (계절·연도 효과 뺀 값)" if ctrl else ""
    base_layout(pts, 400, xaxis=dict(title=dict(text=f"1위 영화 관객, 만 명{lab}", font=dict(size=12, color=MUTED)),
                                      range=[x.min() - 0.03 * span, x.max() + 0.03 * span],
                                      gridcolor="#E4DED5", zeroline=False),
                yaxis=dict(title=dict(text=f"다른 영화 관객, 만 명{lab}", font=dict(size=12, color=MUTED)),
                           gridcolor="#E4DED5", zeroline=False))
    st.plotly_chart(pts, config=PLOT_CFG, width="stretch")
    st.markdown(f'<div class="legend"><span><i class="dot" style="background:{rgba(INK, .4)}"></i>보통 주</span>'
                f'<span><i class="dot" style="background:{PINK}"></i>초대형 흥행 주 (1위 관객 상위 5%)</span></div>',
                unsafe_allow_html=True)

# ---------------- ④ 사례 ----------------
film_years = sorted(big["open_year"].unique().tolist())
section("04 · 사례", "개봉 첫 주만 흔들리고, 다른 영화는 금방 돌아온다",
        "천만 영화 개봉 전 4주 ~ 개봉 후 8주 · 개봉 연도를 고르고 포스터 아래 버튼으로 영화 선택")
def keep_year():
    """선택된 연도를 다시 눌러 해제하면 직전 연도로 되돌린다."""
    if st.session_state["film_year"] is None:
        st.session_state["film_year"] = st.session_state.get("film_year_last", film_years[0])
    st.session_state["film_year_last"] = st.session_state["film_year"]


fy = st.segmented_control("개봉 연도", film_years, default=2019 if 2019 in film_years else film_years[0],
                          key="film_year", format_func=lambda y: f"{y}년", label_visibility="collapsed",
                          on_change=keep_year)
yb = big[big["open_year"] == fy]
if st.session_state.get("film") not in yb["movieNm"].tolist():
    st.session_state["film"] = ("어벤져스: 엔드게임" if "어벤져스: 엔드게임" in yb["movieNm"].tolist()
                                else yb["movieNm"].iloc[0])
name = st.session_state["film"]

cols = st.columns(6, gap="medium")
for col, (_, r) in zip(cols, yb.iterrows()):
    with col:
        st.image(str(HERE / POSTERS[r["movieNm"]]), width="stretch")
        st.markdown(f'<div class="ft" title="{r["movieNm"]}">{r["movieNm"]}</div>'
                    f'<div class="fm">{r["openDt"]:%Y.%m.%d} · {"한국" if r["is_korean"] == True else r["nation"]}</div>'
                    f'<div class="fa">{r["final_aud"] / 1e4:,.0f}만 명</div>', unsafe_allow_html=True)
        sel = r["movieNm"] == name
        if st.button("선택됨" if sel else "보기", key=f"film_{r.name}", type="primary" if sel else "secondary",
                     width="stretch"):
            st.session_state["film"] = r["movieNm"]
            st.rerun()

w, od = window(s_all, d_all, name)
pre, post, w0 = w["rel_week"] < 0, w["rel_week"].between(0, 3), w["rel_week"] == 0
chg = lambda col, m: w.loc[m, col].mean() / w.loc[pre, col].mean() - 1
pr, pchg, rec = peaks[name]
pk_txt = "개봉 주" if pr == 0 else f"개봉 +{pr}주"
rec_txt, rec_col = ("안 줄어듦", MINT_TXT) if rec == 0 else (f"{rec}주 뒤", MINT_TXT) if rec else ("8주 넘게", PINK)


def stat(v, label, color=INK):
    return f'<div class="cs"><div class="cv" style="color:{color}">{v}</div><div class="cl">{label}</div></div>'


pc = lambda v: f"{v:+.0%}"
c_tot = chg("total_aud_est", post)
st.markdown(f"""<div class="case-head"><b>{name}</b><span>{od:%Y.%m.%d} 개봉 · 숫자는 개봉 전 4주 평균 대비</span></div>
<div class="case-stats">
{stat(pk_txt, "① 정점<br>이 영화를 가장 많이 본 주")}
{stat(pc(pchg), "② 정점 주<br>1위가 아닌 영화들", MINT_TXT if pchg >= 0 else PINK)}
{stat(rec_txt, "③ 개봉 전 수준으로<br>돌아오기까지", rec_col)}
{stat(pc(c_tot), "④ 개봉 후 4주 평균<br>극장 전체 관객", MINT_TXT if c_tot >= 0 else PINK)}
</div>""", unsafe_allow_html=True)

GRAY_L = "#B9B0A5"
sq = lambda c: f"<span style='color:{c}'>■</span>"


def tip(r):
    """마우스를 올렸을 때 나오는 설명. 0명인 줄은 뺀다."""
    wk = "개봉 주" if r["rel_week"] == 0 else f"개봉 {r['rel_week']:+d}주"
    rows = [f"<b>{wk}</b>   전체 <b>{r['total_aud_est']:.0f}만 명</b>", ""]
    if r["audiCnt"] > 0:  # 개봉 전 주에는 이 영화 줄을 뺀다
        rows.append(f"{sq(PINK)}  {name}   <b>{r['audiCnt']:.0f}만</b>")
    if r["other_top1"] > 0:
        rows.append(f"{sq(GRAY_L)}  그 주 1위 · {r['top1_name']}   <b>{r['other_top1']:.0f}만</b>")
    rows.append(f"{sq(MINT)}  1위가 아닌 영화들   <b>{r['rest']:.0f}만</b>")
    return "<br>".join(rows)


fig = go.Figure()
layers = [(w["rest"], MINT, "1위가 아닌 영화들"), (w["rest"] + w["other_top1"], GRAY_L, "그 주 1위 (다른 작품)"),
          (w["total_aud_est"], PINK, name)]
for i, (yv, col, nm) in enumerate(layers):
    fig.add_scatter(x=w["rel_week"], y=yv, mode="lines", line=dict(width=0, shape="spline"), name=nm,
                    fill="tozeroy" if i == 0 else "tonexty", hoverinfo="skip",
                    fillgradient=dict(type="vertical", colorscale=[[0, rgba(col, .25)], [1, rgba(col, .85)]]))
# 설명 상자용 보이지 않는 점 (각 주의 맨 위). 그래프 어디에 마우스를 올려도 가장 가까운 주가 뜬다
fig.add_scatter(x=w["rel_week"], y=w["total_aud_est"], mode="markers", marker=dict(size=9, color=INK, opacity=0),
                text=w.apply(tip, axis=1), hovertemplate="%{text}<extra></extra>")
fig.add_vline(x=-0.5, line=dict(color=INK, dash="dot", width=1))
fig.add_vline(x=pr, line=dict(color=PINK, width=1.5))
fig.add_annotation(x=pr, y=1, yref="paper", text=f"<b>정점 ({pk_txt})</b>", showarrow=False, xanchor="left",
                   xshift=6, yanchor="top", font=dict(size=12, color=PINK))
fig.add_annotation(x=-3, y=w.loc[w["rel_week"] == -3, "rest"].iloc[0] / 2, text="<b>1위가 아닌 영화들</b>",
                   showarrow=False, font=dict(size=12, color="#14724A"))
base_layout(fig, 380, hovermode="x", hoverdistance=-1, spikedistance=-1,
            hoverlabel=dict(bgcolor="#FFFFFF", bordercolor="#E6E0D7", align="left",
                            font=dict(family=FONT, size=13, color=INK)),
            xaxis=dict(showspikes=True, spikemode="across", spikesnap="data", spikethickness=1,
                       spikecolor=MUTED, spikedash="dot", tickvals=w["rel_week"], range=[w["rel_week"].min() - 0.3, w["rel_week"].max() + 0.3],
                       ticktext=["개봉" if v == 0 else f"{v:+d}" for v in w["rel_week"]],
                       gridcolor="rgba(0,0,0,0)", title=dict(text="개봉 주 기준 몇 주째", font=dict(size=12, color=MUTED))),
            yaxis=dict(gridcolor="#E4DED5", title=dict(text="관객 (만 명)", font=dict(size=12, color=MUTED))))
sel = pk_df["film"] == name
legend_area = (f'<div class="legend"><span><i class="dot" style="background:{PINK}"></i>{name}</span>'
               f'<span><i class="dot" style="background:{GRAY_L}"></i>그 주 1위 (다른 작품)</span>'
               f'<span><i class="dot" style="background:{MINT}"></i>1위가 아닌 영화들</span></div>')
legend_cmp = (f'<div class="legend"><span><i class="dot" style="background:{PINK}"></i>개봉 주에 몰린 영화</span>'
              f'<span><i class="dot" style="background:{MINT}"></i>천천히 오른 영화</span></div>')
summary_html = f"""<div class="note" style="margin-top:22px">개봉 주에 관객이 몰린 {len(g0)}편은 정점 주에 1위가 아닌 영화들이
<b>{-g0['chg'].max():.0%}~{-g0['chg'].min():.0%}</b> 줄었다가 {int(g0['rec'].max())}주 안에 돌아왔다.
천천히 오른 {len(g1)}편 중 <b>{int((g1['rec'] == 0).sum())}편은 정점 주에도 줄지 않았다</b>.</div>"""
fig.update_layout(height=420)
CMP_H = 420 - 45  # 오른쪽 제목 높이만큼 빼서 두 그래프 아래 끝을 맞춘다
cf = go.Figure()
cf.add_bar(y=pk_df["film"], x=pk_df["chg"], orientation="h",
           marker=dict(color=[rgba(PINK if p == 0 else MINT, 1 if s_ else .22) for p, s_ in zip(pk_df["pr"], sel)]),
           hovertemplate="%{y}: %{x:+.0%}<extra></extra>")
# 숫자는 영화 이름과 겹치지 않게 0선 오른쪽(마이너스) 또는 막대 끝(플러스)에 적는다
for f, c, s_ in zip(pk_df["film"], pk_df["chg"], sel):
    cf.add_annotation(x=max(c, 0), y=f, text=f"<b>{c:+.0%}</b>" if s_ else f"{c:+.0%}", showarrow=False,
                      xanchor="left", xshift=5, font=dict(size=13 if s_ else 11, color=INK if s_ else "#BDB4AA"))
cf.add_vline(x=0, line=dict(color=INK, width=1))
base_layout(cf, CMP_H, xaxis=dict(visible=False, range=[-0.65, 1.15]),
            yaxis=dict(autorange="reversed", tickvals=pk_df["film"], ticksuffix="  ",
                       ticktext=[f"<b style='color:{INK}'>{f}</b>" if f == name else f"<span style='color:#B5ACA2'>{f}</span>" for f in pk_df["film"]],
                       tickfont=dict(size=11.5)), bargap=0.3)
cf.update_layout(margin=dict(l=0, r=44, t=12, b=58))  # 왼쪽 그래프의 가로축 자리만큼 아래를 비워 막대 끝선을 맞춘다
ca, cb = st.columns([2.3, 1], gap="large")
with ca:
    st.plotly_chart(fig, config=PLOT_CFG, width="stretch")
    st.markdown(legend_area, unsafe_allow_html=True)
with cb:
    st.markdown(f'<div style="font-weight:700;font-size:15px">{len(pk_df)}편 비교</div>'
                f'<div style="font-size:12px;color:{MUTED};margin-top:2px">정점 주 1위가 아닌 영화들 변화</div>',
                unsafe_allow_html=True)
    st.plotly_chart(cf, config=PLOT_CFG, width="stretch")
    st.markdown(legend_cmp, unsafe_allow_html=True)
st.markdown(summary_html, unsafe_allow_html=True)

# ---------------- ⑤ 반전 ----------------
section("05 · 반전", "더 크게 줄어든 건 중간급 한국영화였다",
        "대작이 범인이 아니라면, 무엇이 달라졌을까")
# 다리: 시장 전체가 같이 줄었다 (1위 / 1위가 아닌 영화들 주 평균) - yr, d1, d2는 위 공통 계산
bc1, bc2 = st.columns([1.5, 1], gap="large")
with bc1:
    bf = go.Figure()
    xs_ = [f"{y}년" for y in yr.index]
    bf.add_bar(x=xs_, y=yr["others_aud_만"], name="1위가 아닌 영화들", marker_color=rgba(MINT, .65), width=0.55,
               hovertemplate="%{x} 1위가 아닌 영화들 %{y:.0f}만<extra></extra>")
    bf.add_bar(x=xs_, y=yr["top1_aud_만"], name="1위 영화", marker_color=rgba(PINK, .65), width=0.55,
               hovertemplate="%{x} 1위 영화 %{y:.0f}만<extra></extra>")
    tot = yr.sum(axis=1)
    for x_, v in zip(xs_, tot):
        bf.add_annotation(x=x_, y=v, text=f"<b>{v:.0f}만</b>", showarrow=False, yshift=12, font=dict(size=13))
    base_layout(bf, 280, barmode="stack", bargap=0.4, yaxis=dict(visible=False, range=[0, tot.max() * 1.15]),
                xaxis=dict(tickfont=dict(size=13, color=MUTED), showline=True, linecolor=GRAY))
    st.markdown('<div style="font-weight:700;font-size:19px;margin-bottom:4px">극장 전체 · 주 평균 관객</div>',
                unsafe_allow_html=True)
    st.plotly_chart(bf, config=PLOT_CFG, width="stretch")
    st.markdown(f'<div class="legend"><span><i class="dot" style="background:{PINK};opacity:.65"></i>1위 영화</span>'
                f'<span><i class="dot" style="background:{MINT};opacity:.65"></i>1위가 아닌 영화들</span></div>', unsafe_allow_html=True)
with bc2:
    st.markdown(f"""<div style="margin-top:36px">
<div style="display:flex;gap:28px">
<div><div class="cv" style="font-size:34px;color:{PINK}">{d1:+.0%}</div><div class="cl">1위 영화<br>2019년 → 이후 평균</div></div>
<div><div class="cv" style="font-size:34px;color:{MINT_TXT}">{d2:+.0%}</div><div class="cl">1위가 아닌 영화들<br>2019년 → 이후 평균</div></div>
</div>
<div style="font-size:15px;color:#5A524C;margin-top:22px;line-height:1.6">대작도 다른 영화도 함께 반으로 줄었다.<br>시장이 줄면 모두 줄어든다.</div>
<div style="font-weight:700;font-size:22px;margin-top:18px;line-height:1.4">
그런데 유독 더 많이 사라진 쪽이 있다</div></div>""", unsafe_allow_html=True)
st.markdown(f'<div style="font-weight:700;font-size:19px;margin:44px 0 4px">개봉 연도별 허리 영화 (최종 관객 100~500만)</div>'
            f'<div class="sub" style="margin-bottom:4px">사각형 면적 = 영화 수</div>', unsafe_allow_html=True)
k, gapx = 2.2, 2.0
sides = {y: (k * np.sqrt(mid_n[y]), k * np.sqrt(mid_kr[y])) for y in years}
step = max(v[0] for v in sides.values()) + gapx
fig = go.Figure()
for i, y in enumerate(years):
    S, s_ = sides[y]
    x0 = i * step
    ongoing = y >= LAST_WEEK.year
    a = .5 if ongoing else 1
    fig.add_shape(type="rect", x0=x0, x1=x0 + S, y0=0, y1=S, fillcolor=rgba(MINT, .18 * a),
                  line=dict(color="#7FCFAA", width=0.8, dash="3px,2px") if ongoing else dict(width=0))
    fig.add_shape(type="rect", x0=x0, x1=x0 + s_, y0=0, y1=s_, fillcolor=rgba(MINT, .55 * a), line=dict(width=0))
    fig.add_annotation(x=x0 + 0.35, y=0.3, text=f"<b>{mid_kr[y]}</b>", showarrow=False, xanchor="left", yanchor="bottom",
                       font=dict(size=22 if s_ > 6 else 16, color=INK))
    fig.add_annotation(x=x0 + S - 0.25, y=S - 0.25, text=str(mid_n[y]), showarrow=False, xanchor="right", yanchor="top",
                       font=dict(size=13, color=MUTED))
    fig.add_annotation(x=x0, y=-0.6, text=f"<b>{y}</b>" + (" (진행 중)" if ongoing else ""), showarrow=False,
                       xanchor="left", yanchor="top", font=dict(size=15))
    fig.add_scatter(x=[x0 + S / 2], y=[S / 2], mode="markers", marker=dict(size=40, opacity=0), hoverinfo="text",
                    hovertext=f"{y}년 개봉 허리 영화 {mid_n[y]}편<br>한국영화 {mid_kr[y]}편 · 외화 {mid_n[y] - mid_kr[y]}편")
fig.add_shape(type="line", x0=-0.5, x1=len(years) * step, y0=0, y1=0, line=dict(color=INK, width=1))
top = max(v[0] for v in sides.values())
base_layout(fig, 300, xaxis=dict(visible=False, range=[-0.5, len(years) * step]),
            yaxis=dict(visible=False, range=[-2.2, top + 0.6], scaleanchor="x"))
st.plotly_chart(fig, config=PLOT_CFG, width="stretch")
rr = s.groupby("year")["rereleases"].mean()
rr_txt = f"상위 10편 재개봉작 주 {rr.iloc[0]:.2f}편 → {rr.iloc[-1]:.2f}편 ({rr.index[0]} → {rr.index[-1]})" if len(rr) > 1 else ""
st.markdown(f'<div class="legend"><span><i class="dot" style="background:{MINT};opacity:.55"></i>한국영화</span>'
            f'<span><i class="dot" style="background:{MINT};opacity:.2"></i>외화 포함 허리 영화 전체</span>'
            f'<span style="margin-left:auto">{rr_txt}</span></div>', unsafe_allow_html=True)
fo = mid_n - mid_kr
fo_txt = f"{fo[full_n].min()}~{fo[full_n].max()}" if len(full_n) > 1 else f"{fo[full_n[0]]}" if full_n else ""
st.markdown(f'<div class="note" style="margin-top:16px">시장이 절반으로 주는 동안, 허리 영화 중 한국영화는 '
            f'{mid_kr[2019]}편에서 {kr_txt}편으로 더 크게 줄었고, 외화는 {fo[2019]}편에서 {fo_txt}편으로 덜 줄었다. '
            f'빈자리는 재개봉작이 채우고 있다.</div>', unsafe_allow_html=True)

# ---------------- 출처 ----------------
st.markdown(f"""
<div class="foot">데이터: 영화진흥위원회 KOBIS 오픈API 주간 박스오피스(2019, 2023~{LAST_WEEK:%Y.%m.%d} 주, 2020~2022년은 코로나로 제외), 영화 상세정보 ·
전체 관객은 상위 10편 관객을 매출 점유율로 역산한 추정치(영진위 연간 결산과 1% 안팎, 영화별 평균 티켓 가격이 비슷하다는 가정) ·
상관관계이며 인과는 아님 · 포스터 출처: 각 배급사</div>
""", unsafe_allow_html=True)
