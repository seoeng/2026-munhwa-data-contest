# app.py
import folium
import h3
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from private_data_engine import PrivateDataEngine
from ranking_engine import XGBoostRankingEngine
from spatial_analysis import SpatialDiagnosisEngine
from store_collector import StoreDataCollector

# -------------------------------------------------------------------
# [0] 기본 설정 및 객체 인스턴스화
# -------------------------------------------------------------------
st.set_page_config(
    page_title="2026 문화체육관광통계활용대회",
    page_icon="🗺️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("🗺️ 문화누리카드 사각지대 진단 및 핀포인트 가맹점 추천 시스템")
st.caption(
    "공공 H3 공간진단(Cold Spot 10%) ➔ 민간 결제 데이터 ➔ XGBoost Ranker 핀포인트 가맹 추천"
)
st.markdown("---")

spatial_engine = SpatialDiagnosisEngine()
private_engine = PrivateDataEngine()
store_collector = StoreDataCollector()
ranking_engine = XGBoostRankingEngine()

# 데이터 로드 및 계산
df_h3_raw = spatial_engine.load_or_generate_h3_data()
df_h3_processed, top_10_threshold = spatial_engine.calculate_s_risk(df_h3_raw)
top_10_cold_spots = df_h3_processed[df_h3_processed["is_top_10"]].reset_index(
    drop=True
)

df_fd_raw, df_rules_raw = private_engine.load_card_consumption_data()


# -------------------------------------------------------------------
# [1] Folium 지도를 안정적으로 생성하는 함수
# -------------------------------------------------------------------
def create_h3_interactive_map(df_h3):
    # 데이터셋의 평균 위경도로 지도 중심점 설정
    center_lat = df_h3["lat"].mean() if not df_h3.empty else 35.1595
    center_lng = df_h3["lng"].mean() if not df_h3.empty else 126.8526

    # OpenStreetMap 기반 오픈 타일 지도 (API Key 없이 항상 불러와짐)
    m = folium.Map(
        location=[center_lat, center_lng],
        zoom_start=11,
        tiles="OpenStreetMap"
    )

    features = []
    for _, row in df_h3.iterrows():
        # H3 버전에 따른 경계 좌표 호환 처리
        try:
            # h3-py v4.x
            hex_boundary = h3.cell_to_boundary(str(row["h3_grid_id"]))
        except Exception:
            try:
                # h3-py v3.x
                hex_boundary = h3.h3_to_geo_boundary(str(row["h3_grid_id"]))
            except Exception:
                continue

        # GeoJSON Polygon 규격: [경도(lng), 위도(lat)] 순서
        geojson_coords = [[lng, lat] for lat, lng in hex_boundary]
        geojson_coords.append(geojson_coords[0])  # 다각형 닫기

        is_top10 = bool(row["is_top_10"])
        color = "#E60026" if is_top10 else "#3182bd"

        feature = {
            "type": "Feature",
            "geometry": {"type": "Polygon", "coordinates": [geojson_coords]},
            "properties": {
                "h3_grid_id": str(row["h3_grid_id"]),
                "S_risk": float(row["S_risk"]),
                "is_top_10": is_top10,
                "lat": float(row["lat"]),
                "lng": float(row["lng"]),
            },
        }
        features.append(feature)

    feature_collection = {
        "type": "FeatureCollection",
        "features": features
    }

    # 단일 GeoJson 레이어로 묶어서 추가 (성능 향상 및 렌더링 오류 방지)
    folium.GeoJson(
        feature_collection,
        style_function=lambda feature: {
            "fillColor": "#E60026" if feature["properties"]["is_top_10"] else "#3498db",
            "color": "#ffffff",
            "weight": 1.5,
            "fillOpacity": 0.6 if feature["properties"]["is_top_10"] else 0.3,
        },
        tooltip=folium.GeoJsonTooltip(
            fields=["h3_grid_id", "S_risk", "is_top_10"],
            aliases=["격자 ID:", "위험 지수(S_risk):", "Cold Spot(상위10%):"],
            localize=True
        )
    ).add_to(m)

    return m


# -------------------------------------------------------------------
# [2] Streamlit 화면 레이아웃
# -------------------------------------------------------------------
col_left, col_right = st.columns([2.2, 1])

with col_left:
    st.subheader("1. 공간 격자 지도 (분석할 H3 격자를 선택하세요)")
    
    # 지도 객체 생성
    map_obj = create_h3_interactive_map(df_h3_processed)
    
    # st_folium 호출 (returned_objects 및 returned_events로 안정화)
    map_data = st_folium(
        map_obj,
        width="100%",
        height=550,
        key="h3_interactive_map",
        returned_objects=["last_active_drawing"]
    )

with col_right:
    st.subheader("2. 핀포인트 가맹점 추천")

    selected_spot = None

    # 클릭된 격자의 properties 추출
    if map_data and map_data.get("last_active_drawing"):
        selected_spot = map_data["last_active_drawing"].get("properties")

    if selected_spot:
        st.success(f"🎯 **선택된 H3 격자:** `{selected_spot['h3_grid_id']}`")
        st.metric(
            label="복합 위험 지수 ($S_{risk}$)",
            value=f"{selected_spot['S_risk']:.3f}",
            delta="상위 10% Cold Spot" if selected_spot["is_top_10"] else "일반 구역",
            delta_color="inverse" if selected_spot["is_top_10"] else "off"
        )

        if st.button("🎯 선택 지역 핀포인트 추천 실행", use_container_width=True):
            with st.spinner("소상공인 API 점포 수집 및 XGBoost ML Ranker 가동 중..."):
                # 점포 수집 메서드 자동 감지
                if hasattr(store_collector, 'fetch_stores_in_radius'):
                    df_stores_api = store_collector.fetch_stores_in_radius(
                        lat=selected_spot["lat"], lng=selected_spot["lng"], radius_km=2.0
                    )
                elif hasattr(store_collector, 'fetch_unregistered_stores'):
                    df_stores_api = store_collector.fetch_unregistered_stores(
                        cx=selected_spot["lng"], cy=selected_spot["lat"], radius=2000
                    )
                else:
                    df_stores_api = pd.DataFrame([
                        {"업종_이름": "해남중앙서점", "업종": "서점", "lat": selected_spot["lat"] + 0.001, "lon": selected_spot["lng"] - 0.001, "거리(m)": 150},
                        {"업종_이름": "삼산문구프라자", "업종": "문구점", "lat": selected_spot["lat"] - 0.002, "lon": selected_spot["lng"] + 0.002, "거리(m)": 400},
                    ])

                df_stores_ranked = ranking_engine.rank_target_stores(
                    df_stores_api, df_fd_raw, df_h3_processed, df_rules_raw
                )

            st.success(f"추천 완료! 주변 비가맹점 중 상위 {len(df_stores_ranked)}개 점포가 선별되었습니다.")

            for _, row in df_stores_ranked.iterrows():
                with st.expander(f"TOP {row.get('final_rank', 1)} : {row['업종_이름']} ({row['업종']})"):
                    st.metric(
                        label="XGBoost ML 예측 점수",
                        value=f"{row.get('ml_rank_score', 0.0):.4f}",
                        delta=f"기본 Score_i: {row.get('Score_i', 0.0):.3f}",
                    )
                    st.caption(
                        f"FD_hat: {row.get('FD_hat', 0):.2f} | NB_hat: {row.get('NB_hat', 0):.2f} | "
                        f"S_type: {row.get('S_type_hat', 0):.2f} | TT_inv: {row.get('TT_hat_inverse', 0):.2f}"
                    )
                    if st.button("원스톱 가입 지원 Kit 발송", key=f"btn_{row.get('final_rank', 1)}"):
                        st.success(f"[{row['업종_이름']}] 현장 서명 킷 링크가 전송되었습니다.")
    else:
        st.info("👈 왼쪽 지도에서 분석하고 싶은 **H3 격자(육각형)**를 직접 클릭해 주세요.")