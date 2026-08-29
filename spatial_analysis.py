# spatial_analysis.py

import os
import h3
import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler
from config import PATH_H3_RISK, S_RISK_WEIGHTS

class SpatialDiagnosisEngine:
    def __init__(self, weights=S_RISK_WEIGHTS):
        self.weights = weights
        self.scaler = MinMaxScaler()

    def load_or_generate_h3_data(self):
        """H3 공간 격자 데이터 로드 또는 생성"""
        if os.path.exists(PATH_H3_RISK):
            return pd.read_csv(PATH_H3_RISK)
        return pd.DataFrame([
            {"h3_grid_id": "8830e320d3fffff", "vulnerable_pop": 120, "UR_proxy_hat": 0.92, "VR_hat": 0.88, "norm_md": 0.85},
            {"h3_grid_id": "8830e320d1fffff", "vulnerable_pop": 95, "UR_proxy_hat": 0.81, "VR_hat": 0.79, "norm_md": 0.70},
            {"h3_grid_id": "8830e320d5fffff", "vulnerable_pop": 110, "UR_proxy_hat": 0.65, "VR_hat": 0.62, "norm_md": 0.55},
            {"h3_grid_id": "8830e320d7fffff", "vulnerable_pop": 40, "UR_proxy_hat": 0.40, "VR_hat": 0.35, "norm_md": 0.30},
            {"h3_grid_id": "8830e320d9fffff", "vulnerable_pop": 20, "UR_proxy_hat": 0.20, "VR_hat": 0.15, "norm_md": 0.10},
        ])

    def get_h3_center_latlon(self, hex_id):
        """H3 Cell -> 위경도 중심 복원"""
        try:
            return h3.cell_to_latlng(hex_id)
        except Exception:
            try:
                return h3.h3_to_geo(hex_id)
            except Exception:
                return 34.573, 126.598

    def calculate_s_risk(self, df):
        """
        [1단계 공공데이터 공간진단 공식]
        S_risk,i = w1 * UR_hat + w2 * VR_hat + w3 * MD_hat
        """
        df = df.copy()
        ur_col = "UR_proxy_hat" if "UR_proxy_hat" in df.columns else "UR_hat"
        vr_col = "VR_hat" if "VR_hat" in df.columns else "VR_proxy_hat"
        md_col = "norm_md" if "norm_md" in df.columns else "MD_hat"

        w1, w2, w3 = self.weights["w1_UR"], self.weights["w2_VR"], self.weights["w3_MD"]
        df["S_risk"] = ((w1 * df[ur_col]) + (w2 * df[vr_col]) + (w3 * df[md_col])).round(3)

        # 위경도 변환
        centers = df["h3_grid_id"].apply(self.get_h3_center_latlon)
        df["lat"] = [c[0] for c in centers]
        df["lng"] = [c[1] for c in centers]

        # 상위 10% Cold Spot 산출
        top_10_threshold = df["S_risk"].quantile(0.90)
        df["is_top_10"] = df["S_risk"] >= top_10_threshold

        # 2D 평면 visual color (RGBA) 매핑 (extruded=False 시 색상으로 명확히 구분)
        def assign_color(row):
            if row["is_top_10"]:
                return [230, 0, 38, 210]   # Cold Spot 상위 10% (빨강)
            elif row["S_risk"] >= 0.50:
                return [255, 153, 0, 160]  # 중위험 (주황)
            return [46, 204, 113, 120]     # 저위험 (연초록)

        df["fill_color"] = df.apply(assign_color, axis=1)
        return df, top_10_threshold