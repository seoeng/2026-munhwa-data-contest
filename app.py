# app.py
import pydeck as pdk
import streamlit as st

from spatial_analysis import SpatialDiagnosisEngine
from private_data_engine import PrivateDataEngine
from store_collector import StoreDataCollector
from ranking_engine import XGBoostRankingEngine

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
st.caption("공공 H3 공간진단(Cold Spot 10%) ➔ 민간 결제 데이터 ➔ XGBoost Ranker 핀포인트 가맹 추천")
st.markdown("---")

spatial_engine = SpatialDiagnosisEngine()
private_engine = PrivateDataEngine()
store_collector = StoreDataCollector()
ranking_engine = XGBoostRankingEngine()

# 1, 2단계 파이프라인 실행
df_h3_raw = spatial_engine.load_or_generate_h3_data()
df_h3_processed, top_10_threshold = spatial_engine.calculate_s_risk(df_h3_raw)
top_10_cold_spots = df_h3_processed[df_h3_processed["is_top_10"]].reset_index(drop=True)

df_fd_raw, df_rules_raw = private_engine.load_card_consumption_data()

# -------------------------------------------------------------------
# Streamlit 대시보드 UI
# -------------------------------------------------------------------
col_left, col_right = st.columns([2.2, 1])

with col_left:
    st.subheader("1. 문화소외 격자 평면 지도 (Cold Spot 상위 10% 열람)")

    # 2D 평면 H3 격자
    h3_flat_layer = pdk.Layer(
        "H3HexagonLayer",
        df_h3_processed,
        get_hexagon="h3_grid_id",
        get_fill_color="fill_color",
        extruded=False,
        pickable=True,
        wireframe=True,
    )

    # Cold Spot 상위 10% Spotlight Pin
    pin_layer = pdk.Layer(
        "ScatterplotLayer",
        top_10_cold_spots,
        get_position=["lng", "lat"],
        get_color=[255, 255, 255, 255],
        get_line_color=[230, 0, 38, 255],
        get_radius=180,
        line_width_min_pixels=3,
        pickable=True,
    )

    default_lat = top_10_cold_spots["lat"].iloc[0] if not top_10_cold_spots.empty else 34.573
    default_lng = top_10_cold_spots["lng"].iloc[0] if not top_10_cold_spots.empty else 126.598

    st.pydeck_chart(
        pdk.Deck(
            layers=[h3_flat_layer, pin_layer],
            initial_view_state=pdk.ViewState(
                latitude=default_lat, longitude=default_lng, zoom=12, pitch=0
            ),
            tooltip={
                "html": "<b>H3 격자 ID:</b> {h3_grid_id}<br/>"
                "<b>위험지수 ($S_{risk}$):</b> {S_risk}<br/>"
                "<b>상위 10% 여부:</b> {is_top_10}"
            },
        ),
        use_container_width=True,
    )

with col_right:
    st.subheader("2. 상위 10% Cold Spot 핀포인트 추천")

    if not top_10_cold_spots.empty:
        selected_grid_id = st.selectbox(
            "🚨 분석할 상위 10% 심각 문화소외 지역 선택:",
            options=top_10_cold_spots["h3_grid_id"].tolist(),
            format_func=lambda x: f"H3 격자: {x} (위험도: {top_10_cold_spots[top_10_cold_spots['h3_grid_id']==x]['S_risk'].values[0]})",
        )

        selected_spot = top_10_cold_spots[
            top_10_cold_spots["h3_grid_id"] == selected_grid_id
        ].iloc[0]

        st.error(
            f"**[선택된 Cold Spot]**\n- 격자 ID: `{selected_spot['h3_grid_id']}`\n"
            f"- 복합 위험 지수 ($S_{{risk}}$): **{selected_spot['S_risk']}** (상위 10% 기준: {top_10_threshold:.3f})"
        )

        if st.button("🎯 선택 지역 핀포인트 추천 실행", use_container_width=True):
            with st.spinner("소상공인 API 점포 수집 및 XGBoost ML Ranker 가동 중..."):
                # ① store_collector를 통한 주변 비가맹점 수집
                df_stores_api = store_collector.fetch_stores_in_radius(
                    cx=selected_spot["lng"], cy=selected_spot["lat"], radius=2000
                )
                # ② ranking_engine을 통한 Score_i 산출 및 XGBoost 랭킹 선별
                df_stores_ranked = ranking_engine.rank_target_stores(
                    df_stores_api, df_fd_raw, df_h3_processed, df_rules_raw
                )

            st.success(f"추천 완료! 주변 비가맹점 중 상위 {len(df_stores_ranked)}개 점포가 선별되었습니다.")

            for _, row in df_stores_ranked.iterrows():
                with st.expander(f"TOP {row['final_rank']} : {row['업종_이름']} ({row['업종']})"):
                    st.metric(
                        label="XGBoost ML 예측 점수",
                        value=f"{row['ml_rank_score']:.4f}",
                        delta=f"기본 Score_i: {row['Score_i']:.3f}",
                    )
                    st.caption(
                        f"FD_hat: {row['FD_hat']:.2f} | NB_hat: {row['NB_hat']:.2f} | "
                        f"S_type: {row['S_type_hat']:.2f} | TT_inv: {row['TT_hat_inverse']:.2f}"
                    )
                    if st.button("원스톱 가입 지원 Kit 발송", key=f"btn_{row['final_rank']}"):
                        st.success(f"[{row['업종_이름']}] 현장 서명 킷 링크가 전송되었습니다.")
    else:
        st.info("상위 10% 기준에 해당하는 Cold Spot이 존재하지 않습니다.")