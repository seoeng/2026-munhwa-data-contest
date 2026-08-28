import pandas as pd
import numpy as np
import h3
from sklearn.preprocessing import MinMaxScaler
import xgboost as xgb
import streamlit as st
import warnings
warnings.filterwarnings('ignore')

class XGBoostRankingEngine:
    @staticmethod
    @st.cache_data(show_spinner=False)
    def calculate_target_store_score(df_stores, df_fd, df_h3_master, df_apriori, w1=0.30, w2=0.30, w3=0.25, w4=0.15):
        """
        비가맹점 후보 리스트를 받아 실제 데이터 기반의 Score_i를 계산합니다.
        """
        # 1. FD_i (유동동선 결제 밀도) 실제 데이터 결합
        # 점포의 '업종'과 신한카드 데이터의 'GB2'를 기준으로 매핑하여 FD_hat 확보
        df_stores = pd.merge(df_stores, df_fd[['GB2', 'FD_hat']], left_on='업종', right_on='GB2', how='left')
        df_stores['FD_hat'] = df_stores['FD_hat'].fillna(0) # 결제 이력이 없는 업종은 0 처리

        # 2. NB_i (인근 수혜자 수) 실제 데이터 결합 및 정규화[cite: 5]
        # 상가 좌표를 H3 격자 주소(해상도 8)로 변환
        df_stores['h3_grid_id'] = df_stores.apply(lambda row: h3.geo_to_h3(row['lat'], row['lon'], 8), axis=1)
        
        # H3 마스터 테이블에서 해당 격자의 취약계층 인구(vulnerable_pop)를 가져옴[cite: 5]
        df_stores = pd.merge(df_stores, df_h3_master[['h3_grid_id', 'vulnerable_pop']], on='h3_grid_id', how='left')
        df_stores['vulnerable_pop'] = df_stores['vulnerable_pop'].fillna(0)
        
        # 취약계층 인구수 정규화 (NB_hat)
        scaler = MinMaxScaler()
        df_stores['NB_hat'] = scaler.fit_transform(df_stores[['vulnerable_pop']])

        # 3. S_type (Apriori 연관 업종 가중치) 결합[cite: 5]
        # df_apriori는 spatio_temporal_association_rules.csv
        # Consequent(후행) 업종별 최대 Lift 값을 추출
        lift_mapping = df_apriori.groupby('Consequent (후행)')['Lift (향상도)'].max().to_dict()
        
        # 기본 가중치 1.0에, 연관 규칙에 있는 업종은 Lift 값만큼 가점 부여
        df_stores['S_type_raw'] = df_stores['업종'].apply(lambda x: 1.0 + lift_mapping.get(x, 0))
        df_stores['S_type_hat'] = scaler.fit_transform(df_stores[['S_type_raw']])

        # 4. 1 - TT_i (이동시간 역지표) 정규화[cite: 5]
        # 거리가 가까울수록 1이 되도록 역변환 적용
        tt_scaled = scaler.fit_transform(df_stores[['거리(m)']])
        df_stores['TT_hat_inverse'] = 1 - tt_scaled

        # 5. 최종 종합 스코어(Score_i) 가중 합산[cite: 5]
        df_stores['Score_i'] = (w1 * df_stores['FD_hat']) + \
                            (w2 * df_stores['NB_hat']) + \
                            (w3 * df_stores['S_type_hat']) + \
                            (w4 * df_stores['TT_hat_inverse'])

        # 6. ML 랭킹 (XGBoost Ranker)
        df_stores['qid'] = 1
        if len(df_stores) > 1:
            # 임의로 동일한 값이 많을 경우 qcut에서 에러가 날 수 있으므로 rank 사용 후 분할
            df_stores['rank'] = df_stores['Score_i'].rank(method='first')
            df_stores['relevance'] = pd.qcut(df_stores['rank'], q=3, labels=[0, 1, 2])
            
            X = df_stores[['FD_hat', 'NB_hat', 'S_type_hat', 'TT_hat_inverse']]
            y = df_stores['relevance']
            
            ranker = xgb.XGBRanker(objective='rank:ndcg', learning_rate=0.1, n_estimators=100)
            ranker.fit(X, y, qid=df_stores['qid'])

            df_stores['ml_rank_score'] = ranker.predict(X)
            df_final = df_stores.sort_values(by='ml_rank_score', ascending=False)
        else:
            df_stores['ml_rank_score'] = 1.0
            df_final = df_stores

        # 상위 20% 선별 (최소 1개)
        top_n = max(1, int(len(df_final) * 0.2))
        return df_final.head(top_n)