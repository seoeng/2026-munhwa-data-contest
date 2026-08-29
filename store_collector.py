import pandas as pd
import requests
import math
import re
from difflib import SequenceMatcher
import streamlit as st

class StoreDataCollector:
    def __init__(self, store_df=None):
        # 기존 가맹점/비가맹점 데이터프레임 저장
        self.store_df = store_df
        
    def haversine_distance(lat1, lon1, lat2, lon2):
        R = 6371000
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        dphi, dlam = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
        a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlam/2)**2
        return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    def clean_text(text):
        if not isinstance(text, str): return ""
        text = re.sub(r'\(.*?\)', '', text)
        text = re.sub(r'[^\w\s]', '', text)
        return text.replace(" ", "").lower()

    def get_text_similarity(a, b):
        return SequenceMatcher(None, StoreDataCollector.clean_text(a), StoreDataCollector.clean_text(b)).ratio()

    @staticmethod
    @st.cache_data(show_spinner=False)
    def fetch_and_filter_stores(target_lat, target_lon, radius_m=2000):
        """
        선택된 위경도 기준 API 호출 후 기존 가맹점 제거(Anti-Join) 결과를 반환합니다.
        """
        # 1. 기존 가맹점 DB 로드
        try:
            df_existing = pd.read_csv("D:/VSC/mcst/merchant_geocoded_final.csv", encoding="utf-8-sig")
        except:
            # 파일이 없을 경우 빈 DataFrame 생성 (오류 방지)
            df_existing = pd.DataFrame(columns=['latitude', 'longitude', 'merchant_name'])

        # 2. 소상공인 API 호출
        url = f"http://apis.data.go.kr/B553077/api/open/sdsc2/storeListInRadius?radius={radius_m}&cx={target_lon}&cy={target_lat}&type=json&numOfRows=1000&ServiceKey={API_KEY}"
        try:
            response = requests.get(url, timeout=10)
            api_stores = response.json().get('body', {}).get('items', [])
        except Exception as e:
            st.error(f"API 호출 실패: {e}")
            return pd.DataFrame()

        if not api_stores:
            return pd.DataFrame()

        # 3. 화이트/블랙리스트 설정
        blacklist_keywords = ['식당', '식료품', '카페', '제과', '빵', '주점', '호프', '유흥', '단란', '다방', '마트', '슈퍼', '편의점', '잡화', '다이소', '화장품', '전자기기', '침구', '가구', '의류', '신발', '패션', '복장', '양복', '미용', '이발', '네일', '목욕', '찜질', '타투', '병원', '의원', '약국', '학원', '교습', '부동산', '종교', '교회', '사찰', '복권']
        whitelist_keywords = ['서점', '도서', '만화', '음반', '악기', '영화', '극장', '공연', '미술', '박물관', '화랑', '공예', '문구', '화방', '표구', '사진', '공방', '한복', '여행', '관광', '렌터카', '캠핑', '야영', '수목원', '동물원', '식물원', '온천', '테마파크', '워터파크', '아쿠아리움', '놀이공원', '호텔', '리조트', '콘도', '모텔', '게스트하우스', '민박', '여관', '체육', '스포츠', '자전거', '낚시', '수영', '헬스', '요가', '필라테스', '볼링', '탁구', '당구', '사격', '승마', '스케이트', '스키', '무술', '레저']

        candidate_stores = []

        # 4. 필터링 및 Anti-Join 수행
        for store in api_stores:
            store_name = store.get('bizesNm', '')
            store_lat = float(store.get('lat', 0))
            store_lon = float(store.get('lon', 0))
            store_category_full = str(store.get('indsMclsNm', '')) + " " + str(store.get('indsSclsNm', ''))
            
            if any(black in store_category_full for black in blacklist_keywords):
                continue
                
            if not any(white in store_category_full for white in whitelist_keywords):
                continue
                
            is_duplicate = False
            for _, exist_row in df_existing.iterrows():
                # CSV 컬럼명이 실제와 맞는지 확인 필요 (여기서는 latitude, longitude, merchant_name 가정)
                if 'latitude' in exist_row and 'longitude' in exist_row and 'merchant_name' in exist_row:
                    exist_lat, exist_lon = exist_row['latitude'], exist_row['longitude']
                    exist_name = exist_row['merchant_name'] 
                    
                    if StoreDataCollector.haversine_distance(store_lat, store_lon, exist_lat, exist_lon) <= 50:
                        if StoreDataCollector.get_text_similarity(store_name, exist_name) >= 0.75:
                            is_duplicate = True
                            break 
                        
            if not is_duplicate:
                candidate_stores.append({
                    '상호명': store_name,
                    '업종': store.get('indsSclsNm', ''), 
                    'lat': store_lat,
                    'lon': store_lon,
                    '거리(m)': round(StoreDataCollector.haversine_distance(target_lat, target_lon, store_lat, store_lon), 1)
                })

        return pd.DataFrame(candidate_stores)