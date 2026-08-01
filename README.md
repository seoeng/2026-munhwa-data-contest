# 🏛️ 통합문화이용권(문화누리카드) 문화 소외 사각지대 정밀 진단 및 핀포인트 가맹점 추천 모델

> **2026 문화체육관광통계활용대회 출품작**  
> 행정동 단위 통계의 한계를 극복하기 위해 **H3/S2 공간 격자 기반 Cold Spot 진단**과 **민간 결제 데이터(신한카드) 기반 생활 동선 분석**을 결합하여, 수혜층의 실제 동선 길목에 위치한 **최적의 핀포인트 가맹점을 추천 및 행정 연동**하는 데이터 기반 공공 솔루션입니다.

---

## 📌 주요 분석 및 모델링 체계 (3-Step Pipeline)

```text
[1단계: 공간 진단 (Cold Spot)]    ➔    [2단계: 민간데이터 (생활 동선)]    ➔    [3단계: 핀포인트 가맹점 추천]
• H3/S2 Spatial Grid (100m~500m)       • 신한카드 가맹점/소비 데이터 결합       • 정규화 변수 기반 Score_i 산출
• DBSCAN 가맹점 공백지 탐지            • KDE (시공간 결제 밀도 분석)             • XGBoost / Random Forest Ranker
• 복합 고위험 지수(S_risk) 산출         • Apriori 연관성 분석 및 시계열 패턴      • 지자체 대시보드 및 원스톱 Kit 연동

```

---

## 🛠️ 주요 분석 단계별 상세 내용

### 1️⃣ [공공데이터] H3/S2 격자화 기반 공간 진단 (Cold Spot 도출)

행정동 단위 통계의 한계를 넘어 $100\text{m} \sim 500\text{m}$ 단위의 문화 소외 고위험 구역(Cold Spot)을 정밀하게 도출합니다.

* **수집 데이터:** 통합문화이용권(문화누리카드) 집계 데이터, 지능형 공간 데이터(GIS Polygon, 기존 가맹점 좌표, 대중교통 접근성)
* **적용 기술:** H3/S2 격자화 + Getis-Ord Gi* / DBSCAN + 위험 지수($S_{\text{risk}}$) 산출
* **분석 목적:** 넓은 행정동 단위 평균 통계에 묻히는 오지, 산간 마을의 실제 문화 소외 사각지대를 정밀하게 발견
* **최종 산출물:** 격자 단위 고위험 스코어 산출 및 지도상 시각화를 통한 최종 '문화 소외 사각지대 및 고위험 구역(Cold Spot)' 확정 도출
* **분석 프로세스:**
`[공공데이터 수집]` ➔ `[공간 격자화 (H3/S2)]` ➔ `[가맹점 공백지 탐지 (DBSCAN)]` ➔ `[위험 지표 정규화]` ➔ `[고위험 스코어링 ($S_{\text{risk}}$)]` ➔ `[최종 고위험 구역(Cold Spot) 추출]`

#### 📐 세부 수행 단계

1. **[1단계] 공간 격자화 (H3 / S2 Spatial Grid)**
* 행정구역(행정동·리) 경계를 $100\text{m} \sim 500\text{m}$ 단위의 일정한 격자 공간으로 잘게 분할합니다.


2. **[2단계] 밀도 기반 군집화 (DBSCAN)**
* 위치 좌표점의 밀도를 기준으로 그룹을 생성하는 머신러닝 군집화 알고리즘입니다.
* 가맹점 밀집 상권은 하나의 군집으로 묶고, 밀도가 낮아 가맹점이 없는 사각지대를 노이즈(Noise) 및 공백 구역으로 정밀 식별합니다.


3. **[3단계] 지표 정규화 (Min-Max Normalization)**
* 서로 다른 단위(비율, 인구수, 이동시간 등)를 $0 \sim 1$ 사이의 동일한 비율 스케일로 변환하여 단위 차이로 인한 결과 왜곡을 방지합니다.


4. **[4단계] 복합 고위험 지수 ($S_{\text{risk}}$) 산출**
* 정규화된 3가지 지표에 가중치를 부여하여 가중 합산하는 복합 지수 평가 모델입니다.



#### 🧮 복합 고위험 지수 산식

$$S_{\text{risk}, i} = w_1 \cdot \widehat{UR}_i + w_2 \cdot \widehat{VR}_i + w_3 \cdot \widehat{MD}_i \quad \left(\text{단, } \sum w_k = 1\right)$$

* $\widehat{UR}_i$ (Unused Rate): 격자 $i$의 정규화된 문화누리카드 불용률 (미소진액 / 총 발급액)
* $\widehat{VR}_i$ (Vulnerable Ratio): 격자 $i$의 정규화된 취약계층 비중 (수급자·차상위·고령자·장애인 인구 / 총인구)
* $\widehat{MD}_i$ (Movement Distance/Time): 격자 $i$ 중심점에서 가맹점까지의 정규화된 대중교통/보행 이동시간 (시간이 길수록 위험도 증가)

---

### 2️⃣ [민간데이터] 생활 동선 및 시공간 패턴 분석 (Anchor 도출)

Cold Spot 거주 수혜층의 실제 생활 거점(핫스팟) 및 생필품 구매 동선 연관 업종을 도출합니다.

* **수집 데이터:** 신한카드 가맹점/소비 데이터 (업종, 결제 시각, 매출액, 결제 건수)
* **적용 기술:** KDE(시공간 결제 밀도 분석) + Apriori(연관성 분석)
* **분석 목적:** 사각지대 거주민들의 실제 주 생활 동선 핫스팟 및 연관 업종 군집을 도출하여 핀포인트 추천 모델의 핵심 입력 변수 가공
* **최종 산출물:** 사각지대 주민들의 실제 주 생활 동선 핫스팟 지도 시각화, 주요 이용 시공간 거점 및 연관 업종 군집 확정, 유동동선 결제 밀도($\widehat{FD}_i$) 산출
* **분석 프로세스:**
`[1단계 고위험 구역 격자와 신한카드 결제 데이터 결합]` ➔ `[주 생활 거점 도출 (KDE)]` ➔ `[업종 간 방문 패턴 및 동선 연관성 분석 (Apriori)]` ➔ `[시계열 패턴 분석 및 지표 가공]`

#### 📐 세부 수행 단계

1. **[1단계] 시공간 결제 밀도 분석 (Kernel Density Estimation - KDE)**
* 결제 데이터의 밀도를 연속적인 핫스팟 면 형태로 추정하는 공간 통계 기법입니다.
* 개인정보 이슈를 회피하기 위해 특정 공간 격자 내 결제 집계 데이터만을 가공하여 기술적·법적 한계를 방어합니다.
* 사각지대 거주민들이 특정 시간대(장날, 병원 진료 시간, 장보기 시간 등)에 주로 모이는 시공간 거점(Spatio-temporal Anchor)을 도출합니다.


2. **[2단계] 업종 연관성 분석 (Association Rule Mining / Apriori)**
* 거래 데이터 내 항목 간 함께 발생하는 연관 규칙을 도출하는 데이터 마이닝 알고리즘 (지지도, 신뢰도, 향상도 활용)입니다.
* 취약계층이 필수 생필품이나 의료 이용 시 동선상에서 함께 이용하는 연관 업종(예: 약국 이용 후 인근 문구/서점 이용 패턴)을 도출합니다.


3. **[3단계] 시계열 결제 패턴 집계 분석 (Time-Series Aggregation)**
* 요일별 및 시간대별 승인 건수와 매출액 변화를 시계열 축으로 정률 가공하는 분석 기법입니다.
* 주민들의 주 활동 요일 및 피크 타임을 파악하여 가맹점 유치 타깃팅 및 향후 이동형 차량 방문 스케줄링의 기초 데이터로 활용합니다.



---

### 3️⃣ [트랙 A] 핀포인트 가맹점 추천 및 행정 연동

고위험 구역 거주자의 동선 길목에 위치한 미등록 점포 중, 가맹 전환 시 소진 효과가 가장 높은 상위 점포($10 \sim 20\%$)를 핀포인트로 정밀 추천합니다.

* **적용 기술:** Min-Max 정규화 변수 기반 타깃 점포 스코어링 ($Score_i$) + XGBoost / Random Forest Ranker
* **행정 연동:** 지자체 공무원용 행정 대시보드 구축 + 원스톱 가입 지원 킷(Kit) 제공
* **최종 산출물:** 지역별 전환 유효성 상위 핀포인트 비가맹점 리스트, 지자체 행정 연동 모니터링 대시보드, 현장 담당자 전용 가맹 유치 가이드라인
* **분석 프로세스:**
`[1·2단계 분석 결과 결합 및 미등록 점포 수집]` ➔ `[정규화 기반 타깃 점포 스코어링 ($Score_i$)]` ➔ `[우선순위 랭킹 선별 (XGBoost/Random Forest Ranker)]` ➔ `[지자체 대시보드 구축 및 현장 연동]`

#### 📐 세부 수행 단계

1. **[1단계] 정규화 기반 핀포인트 가맹 점포 스코어링 (Target Store Scoring)**
* 서로 다른 단위의 왜곡을 방지하기 위해 Min-Max 정규화($0 \sim 1$)를 적용하고 가중 합산(Weighted Sum)하여 비가맹 점포($i$)의 전환 유효성 점수를 산출합니다.


2. **[2단계] 우선순위 랭킹 알고리즘 (XGBoost / Random Forest Ranker)**
* 머신러닝 기반 랭킹 학습(Learning to Rank)을 통해 가맹 전환 시 예상 카드 소진액 증가율 및 파급력이 가장 큰 상위 $10 \sim 20\%$ 핀포인트 점포를 정밀 예측 및 선별합니다.


3. **[3단계] 지자체 행정 연동 대시보드 (Admin Dashboard)**
* GIS 지도 기반 행정구역별 고위험 구역(Cold Spot) 및 추천 상위 핀포인트 점포 목록 시각화를 제공합니다.
* 현장 담당자용 원스톱 가입 지원 킷(Kit) 모바일 서명 프로세스와 연동하여 현장 가입을 지원합니다.



#### 🧮 타깃 점포 스코어링 산식

$$Score_i = w_1 \cdot \widehat{FD}_i + w_2 \cdot \widehat{NB}_i + w_3 \cdot S_{\text{type}, i} + w_4 \cdot (1 - \widehat{TT}_i) \quad \left(\text{단, } \sum w_k = 1\right)$$

* $\widehat{FD}_i$ (유동동선 결제 밀도 / Foot-traffic Density): 신한카드 KDE 분석 기반 점포 주변 수혜층 유동 결제 밀도
* $\widehat{NB}_i$ (인근 수혜자 수 / Nearby Beneficiaries): 점포 기준 반경 $1\text{km}$ 이내 거주 수혜자(고령자·장애인) 수
* $S_{\text{type}, i}$ (업종 적합성 가중치 / Category Suitability): GB2/GB3 업종별 문화누리카드 가맹 적합도 및 선호 가중치 (예: 서점·사진관 $1.0$, 문구·체육 $0.8$ 등)
* $1 - \widehat{TT}_i$ (대중교통 이동시간 역지표 / Transit Travel Time Inverse): 거점에서 점포까지 소요 시간의 역지표 (이동시간이 짧을수록 높은 점수)

---

## 📂 저장소 구조 (Directory Structure)

```text
├── data/
│   ├── raw/                 # 공공데이터 및 신한카드 원천 데이터 (Git Tracking Excluded)
│   └── processed/           # H3 격자 매핑 및 전처리 완료 데이터
├── notebooks/
│   ├── 01_spatial_grid_and_dbscan.ipynb      # [1단계] H3 Grid 생성, DBSCAN & S_risk 산출
│   ├── 02_kde_and_association_rules.ipynb   # [2단계] KDE 밀도 분석 및 Apriori 동선 연관 분석
│   └── 03_pinpoint_store_ranker.ipynb       # [3단계] Score_i 산출 및 ML 기반 랭킹 추천
├── src/
│   ├── grid_utils.py        # H3 / S2 spatial indexing 모듈
│   ├── metrics.py           # S_risk 및 Store Score_i 산출 함수
│   └── ranker.py            # Learning to Rank 모델 정의
├── dashboard/               # 지자체 공무원용 대시보드 (Streamlit / Dash)
├── requirements.txt         # 실행 환경 패키지 목록
└── README.md

```

---

## 💻 Tech Stack

| 구분 | 기술 스택 |
| --- | --- |
| **Language** | `Python 3.10+` |
| **Geospatial Analytics** | `h3-py`, `s2geometry`, `geopandas`, `shapely`, `pydeck`, `folium` |
| **Data & Machine Learning** | `pandas`, `numpy`, `scikit-learn`, `xgboost`, `mlxtend` (Apriori) |
| **Dashboard & Web** | `streamlit` |

---

## 🚀 Quick Start

```bash
# 1. Repository Clone
git clone [https://github.com/YOUR_USERNAME/2026-munhwa-data-contest.git](https://github.com/YOUR_USERNAME/2026-munhwa-data-contest.git)
cd 2026-munhwa-data-contest

# 2. Virtual Environment & Dependencies Setup
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 3. Dashboard Run
streamlit run dashboard/app.py

```

---

## 📜 License

본 프로젝트는 **MIT License**에 따라 자유롭게 활용할 수 있습니다.

```

```
