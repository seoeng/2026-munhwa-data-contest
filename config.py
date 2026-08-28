# config.py
import os

# -------------------------------------------------------------------
# 1. API 키 및 공통 경로
# -------------------------------------------------------------------
DEFAULT_PUBLIC_DATA_API_KEY = "zhRkQwq9b7wUxNcfCpExuF8dKyJj7QVGp8Ko42bNutu81rDhCWXe6oTaVzj4KkTVgRDC76xB8d7sy6Dcb9DT6A%3D%3D"

BASE_DATA_DIR = "../streamlit/"
PATH_H3_RISK = os.path.join(BASE_DATA_DIR, "h3_cultural_vulnerability_risk_score.csv")
PATH_CARD_FD = os.path.join(BASE_DATA_DIR, "spatio_temporal_density_FD_age_adjusted.csv")
PATH_APRIORI_RULES = os.path.join(BASE_DATA_DIR, "spatio_temporal_association_rules.csv")

# -------------------------------------------------------------------
# 2. 파이프라인 가중치 파라미터 (Sum = 1.0)
# -------------------------------------------------------------------
# [1단계] 복합 고위험 지수 (S_risk) 가중치
S_RISK_WEIGHTS = {
    "w1_UR": 0.40,  # UR_proxy_hat: 카드 미사용(불용) 비율
    "w2_VR": 0.35,  # VR_hat: 취약계층 비중
    "w3_MD": 0.25   # norm_md: 대중교통 이동시간
}

# [3단계] 핀포인트 타깃 점포 스코어 (Score_i) 가중치
TARGET_STORE_WEIGHTS = {
    "w1_FD": 0.30,     # FD_hat: 유동동선 결제 밀도 (신한카드 KDE)
    "w2_NB": 0.30,     # NB_hat: 반경 1km 이내 거주 수혜자 수
    "w3_Stype": 0.25,  # S_type: 업종 적합성 가중치 (Apriori 연관성)
    "w4_TT": 0.15      # 1 - TT_hat: 대중교통 이동시간 역지표
}