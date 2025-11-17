# app.py
from pathlib import Path

import pandas as pd
import pydeck as pdk
import streamlit as st

# ======================
# 기본 설정
# ======================
st.set_page_config(page_title="국토종주 자전거길 전체 시각화", layout="wide")
st.title("🚴 국토종주 자전거길 — 전체 노선 시각화 (2D)")

CSV_PATH = Path(r"D:\Project\자전거길\data\★국토종주 자전거길 노선좌표.csv")


# ======================
# 데이터 로드 함수
# ======================
@st.cache_data
def load_data(path: Path) -> pd.DataFrame:
    encodings = ["utf-8-sig", "cp949", "utf-8"]
    last_err = None
    for enc in encodings:
        try:
            df = pd.read_csv(path, encoding=enc)
            df.attrs["encoding"] = enc
            return df
        except Exception as e:
            last_err = e
    raise last_err


# ======================
# 메인 로직
# ======================
df = load_data(CSV_PATH)

# 컬럼 이름 정리
df = df.rename(
    columns={
        "순서": "order",
        "국토종주 자전거길": "route_id",
        "위도(LINE_XP)": "lat",
        "경도(LINE_YP)": "lon",
    }
)

# 숫자형 변환
df["order"] = pd.to_numeric(df["order"], errors="coerce")
df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
df["route_id"] = pd.to_numeric(df["route_id"], errors="coerce")

# 결측치 제거
df = df.dropna(subset=["order", "lat", "lon", "route_id"])

# 좌표 개요 보여주기
st.caption(
    f"총 노선 수: **{df['route_id'].nunique():,}개**, "
    f"총 좌표 수: **{len(df):,}개**"
)

if df.empty:
    st.error("데이터가 비어 있습니다. CSV 내용을 한 번 확인해 주세요.")
    st.stop()

# ======================
# 2D 지도용 Path 데이터 만들기
# ======================
# 각 route_id 별로 [lon, lat] 리스트(path)를 만들기
path_df = (
    df.sort_values(["route_id", "order"])
      .groupby("route_id")
      .apply(lambda g: g[["lon", "lat"]].values.tolist())
      .reset_index(name="path")
)

# 라인 색을 route_id별로 다르게 주고 싶으면 간단히 정수값을 RGB로 매핑
# (너무 신경 안 써도 되면 대충 나눠서 씀)
def route_to_color(route_id: int) -> list:
    # route_id에 따라 반복되는 색 패턴
    base_colors = [
        [0, 128, 255],
        [0, 200, 100],
        [255, 100, 0],
        [200, 0, 150],
        [150, 150, 0],
    ]
    idx = int(route_id) % len(base_colors)
    return base_colors[idx]

path_df["color"] = path_df["route_id"].apply(route_to_color)

# ======================
# 중심 좌표 계산 (전체 평균)
# ======================
center_lat = df["lat"].mean()
center_lon = df["lon"].mean()

# ======================
# pydeck PathLayer (2D)
# ======================
layer = pdk.Layer(
    "PathLayer",
    data=path_df,
    get_path="path",
    get_color="color",       # route_id별 색상
    width_scale=3,
    width_min_pixels=2,
    pickable=True,
)

# pitch=0 → 완전 평면 2D 지도
view_state = pdk.ViewState(
    latitude=center_lat,
    longitude=center_lon,
    zoom=8,      # 필요하면 7~10 사이로 조절
    pitch=0,     # ★ 3D 기울기 없이 2D
    bearing=0,
)

deck = pdk.Deck(
    layers=[layer],
    initial_view_state=view_state,
    tooltip={"text": "노선 ID: {route_id}"},
    map_style="light",   # 필요하면 'road', 'satellite' 등으로 변경
)

st.pydeck_chart(deck)

st.subheader("원본 좌표 데이터 (일부 미리보기)")
st.dataframe(
    df[["order", "route_id", "lat", "lon"]]
    .sort_values(["route_id", "order"])
    .head(500),
    use_container_width=True,
)
