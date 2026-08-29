# private_data_engine.py

import os
import pandas as pd
from config import PATH_CARD_FD, PATH_APRIORI_RULES

class PrivateDataEngine:
    def load_card_consumption_data(self):
        """신한카드 시공간 결제 밀도(FD_hat) 및 Apriori 규칙 데이터 로드"""
        if os.path.exists(PATH_CARD_FD):
            df_fd = pd.read_csv(PATH_CARD_FD)
        else:
            df_fd = pd.DataFrame([
                {"GB2": "서점", "FD_hat": 0.88},
                {"GB2": "문구점", "FD_hat": 0.72},
                {"GB2": "사진관", "FD_hat": 0.65},
                {"GB2": "체육용품", "FD_hat": 0.50},
            ])

        if os.path.exists(PATH_APRIORI_RULES):
            df_rules = pd.read_csv(PATH_APRIORI_RULES)
        else:
            df_rules = pd.DataFrame([
                {"Consequent (후행)": "서점", "Lift (향상도)": 2.40},
                {"Consequent (후행)": "문구점", "Lift (향상도)": 1.85},
                {"Consequent (후행)": "사진관", "Lift (향상도)": 1.45},
            ])

        return df_fd, df_rules