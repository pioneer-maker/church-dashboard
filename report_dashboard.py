import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import re
import numpy as np

# --- Configuration ---
st.set_page_config(
    page_title="춘천순복음교회 부흥 보고서",
    page_icon="⛪",
    layout="wide",
    initial_sidebar_state="expanded"
)

SHEET_ID = '1lr2067vpuJ7kFjf0qsnjBJ8SiG7_BpgAlmfwKxf03YM'
SHEET_CSV_URL = f'https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv'

COLORS = {
    'primary_blue': '#2E5EAA',
    'navy': '#1B4F72',
    'orange': '#F39C12',
    'green': '#27AE60',
    'red': '#E74C3C',
    'purple': '#8E44AD',
    'teal': '#16A085',
    'pink': '#E91E63',
    'light_blue': '#5DADE2',
    'light_green': '#58D68D',
    'light_orange': '#F8B739',
    'gray': '#BDC3C7',
}

# --- Custom CSS ---
st.markdown("""
<style>
    .main { background-color: #F8F9FA; }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 24px; border-radius: 16px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        text-align: center; color: white;
    }
    .metric-card-blue { background: linear-gradient(135deg, #2E5EAA 0%, #5DADE2 100%); }
    .metric-card-orange { background: linear-gradient(135deg, #F39C12 0%, #F8B739 100%); }
    .metric-card-green { background: linear-gradient(135deg, #27AE60 0%, #58D68D 100%); }
    .metric-card-pink { background: linear-gradient(135deg, #E91E63 0%, #F48FB1 100%); }
    .metric-card-purple { background: linear-gradient(135deg, #8E44AD 0%, #AF7AC5 100%); }
    .metric-card-red { background: linear-gradient(135deg, #E74C3C 0%, #EC7063 100%); }
    .metric-card .card-label { font-size: 14px; font-weight: 600; opacity: 0.9; margin-bottom: 4px; }
    .metric-card .card-value { font-size: 36px; font-weight: 800; line-height: 1.2; }
    .metric-card .card-unit { font-size: 16px; font-weight: 500; opacity: 0.85; }
    .section-divider { margin: 30px 0; border-top: 2px solid #E8E8E8; }
</style>
""", unsafe_allow_html=True)

def metric_card(label, value, unit, color_class=""):
    return f"""
    <div class="metric-card {color_class}">
        <div class="card-label">{label}</div>
        <div class="card-value">{value}</div>
        <div class="card-unit">{unit}</div>
    </div>
    """

# --- Helper Functions ---
@st.cache_data(ttl=300)
def load_data():
    try:
        df = pd.read_csv(SHEET_CSV_URL)
        return df
    except Exception as e:
        st.error(f"구글 스프레드시트 로드 실패: {e}")
        return None

def parse_date(date_str):
    if pd.isna(date_str) or str(date_str).strip() in ('', '0000-00-00'):
        return None
    try:
        s = str(date_str).strip()
        if len(s) == 8 and s.isdigit():
            return pd.to_datetime(s, format='%Y%m%d')
        if '-' in s:
            return pd.to_datetime(s)
        return None
    except Exception:
        return None

def age_group(age):
    if age < 10: return '0-9세'
    elif age < 20: return '10-19세'
    elif age < 30: return '20-29세'
    elif age < 40: return '30-39세'
    elif age < 50: return '40-49세'
    elif age < 60: return '50-59세'
    elif age < 70: return '60-69세'
    elif age < 80: return '70-79세'
    else: return '80세+'

def age_bracket(age):
    if age < 40: return '청년층 (0-39세)'
    elif age < 60: return '장년층 (40-59세)'
    else: return '노년층 (60세+)'

def extract_district(address):
    if pd.isna(address) or address == '':
        return '정보없음'
    for pattern in [r'춘천시\s+(\w+동)', r'춘천시\s+(\w+면)', r'(\w+동)\s+', r'(\w+면)\s+']:
        match = re.search(pattern, str(address))
        if match:
            return match.group(1)
    return '기타'

def extract_kyogu(guyeok_str):
    if pd.isna(guyeok_str) or guyeok_str == '':
        return None
    parts = str(guyeok_str).split('>')
    return parts[0].strip() if parts else None

def extract_jiyeok(guyeok_str):
    if pd.isna(guyeok_str) or guyeok_str == '':
        return None
    parts = str(guyeok_str).split('>')
    return parts[1].strip() if len(parts) > 1 else None

def plotly_layout(fig, height=400):
    fig.update_layout(
        height=height,
        margin=dict(l=20, r=20, t=50, b=20),
        font=dict(family="Malgun Gothic, sans-serif", size=13),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='#FAFAFA',
    )
    return fig


# --- Main ---
def main():
    st.title("⛪ 춘천순복음교회 발전, 성장 및 부흥 보고서")
    st.markdown(f"**보고일:** {datetime.now().strftime('%Y년 %m월 %d일')} | **작성:** 데이터 분석팀")
    st.divider()

    df = load_data()
    if df is None:
        st.error("구글 스프레드시트에서 데이터를 불러올 수 없습니다. 시트 공유 설정을 확인하세요.")
        return

    # --- Preprocessing ---
    df['최종심방일_parsed'] = df['최종심방일'].apply(parse_date)
    df['등록일_parsed'] = df['등록일'].apply(parse_date)
    if '최종수정일' in df.columns:
        df['최종수정일_parsed'] = df['최종수정일'].apply(parse_date)

    today = datetime.now()
    total_members = len(df)

    df_age = df[df['나이'] > 0].copy() if '나이' in df.columns else pd.DataFrame()
    if not df_age.empty:
        df_age['연령대'] = df_age['나이'].apply(age_group)
        df_age['연령대분류'] = df_age['나이'].apply(age_bracket)
        avg_age = df_age['나이'].mean()
        senior_pct = (df_age['나이'] >= 60).sum() / len(df_age) * 100
    else:
        avg_age = 0
        senior_pct = 0

    df_visit = df[df['최종심방일_parsed'].notna()].copy()
    if not df_visit.empty:
        df_visit['심방경과일'] = (today - df_visit['최종심방일_parsed']).dt.days
        not_visited_1y = (df_visit['심방경과일'] >= 365).sum()
    else:
        not_visited_1y = 0

    df_reg = df[df['등록일_parsed'].notna()].copy()
    if not df_reg.empty:
        df_reg['등록년도'] = df_reg['등록일_parsed'].dt.year
        new_reg_this_year = (df_reg['등록년도'] == today.year).sum()
        new_reg_last_year = (df_reg['등록년도'] == today.year - 1).sum()
    else:
        new_reg_this_year = 0
        new_reg_last_year = 0

    female_pct = (df['성별'] == '여').sum() / len(df) * 100 if '성별' in df.columns else 0

    # --- Sidebar ---
    st.sidebar.header("📑 목차")
    menu = st.sidebar.radio(
        "이동하기",
        ["1. 요약 (Executive Summary)",
         "2. 인구통계 분석",
         "3. 성장 추이 분석",
         "4. 지리 및 조직 분석",
         "5. 부흥 전략 (Roadmap)"]
    )
    st.sidebar.divider()
    st.sidebar.info("💡 이 대시보드는 목사님의 의사결정을 지원하기 위해 제작되었습니다.")

    # =========================================================================
    # 1. 요약
    # =========================================================================
    if menu == "1. 요약 (Executive Summary)":
        st.header("1. 요약 (Executive Summary)")
        st.markdown("> **\"네 시작은 미약하였으나 네 나중은 심히 창대하리라\" (욥기 8:7)**")
        st.subheader("🚨 핵심 진단: '골든타임'의 위기이자 기회")

        c1, c2, c3, c4, c5 = st.columns(5)
        with c1:
            st.markdown(metric_card("전체 회원", f"{total_members:,}", "명", "metric-card-blue"), unsafe_allow_html=True)
        with c2:
            st.markdown(metric_card("평균 연령", f"{avg_age:.1f}", "세", "metric-card-orange"), unsafe_allow_html=True)
        with c3:
            st.markdown(metric_card("올해 신규 등록", f"{new_reg_this_year}", "명", "metric-card-green"), unsafe_allow_html=True)
        with c4:
            st.markdown(metric_card("여성 비율", f"{female_pct:.1f}", "%", "metric-card-pink"), unsafe_allow_html=True)
        with c5:
            st.markdown(metric_card("1년+ 미심방", f"{not_visited_1y:,}", "명", "metric-card-red"), unsafe_allow_html=True)

        st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

        st.warning("""
        **[긴급 제언]**
        1. **심방 시스템 붕괴**: 1,600명 이상의 성도가 1년 넘게 심방을 받지 못했습니다.
        2. **성장 정체**: 전년 대비 신규 등록이 급감했습니다.
        3. **고령화**: 60대 이상이 43%를 차지합니다.

        지금이 바로 **'심방 회복'**과 **'전도 재점화'**를 위한 골든타임입니다.
        """)

        # --- 인포그래픽: 성별 + 인구 피라미드 + 연령 분포 ---
        st.markdown("### 📊 회원 인구통계 인포그래픽")

        col_left, col_center, col_right = st.columns([1, 2, 1])

        with col_left:
            if '성별' in df.columns:
                gender_counts = df['성별'].value_counts()
                fig_gender = go.Figure(data=[go.Pie(
                    labels=gender_counts.index,
                    values=gender_counts.values,
                    hole=0.55,
                    marker_colors=[COLORS['light_blue'], COLORS['pink']],
                    textinfo='label+percent',
                    textfont_size=14,
                )])
                fig_gender.update_layout(
                    title=dict(text="성별 분포", font=dict(size=18, color=COLORS['navy'])),
                    showlegend=False,
                    annotations=[dict(text=f"{total_members:,}명", x=0.5, y=0.5, font_size=18, showarrow=False)],
                )
                plotly_layout(fig_gender, height=350)
                st.plotly_chart(fig_gender, width='stretch')

        with col_center:
            if not df_age.empty and '성별' in df_age.columns:
                age_order = ['0-9세', '10-19세', '20-29세', '30-39세', '40-49세',
                             '50-59세', '60-69세', '70-79세', '80세+']
                age_gender = pd.crosstab(df_age['연령대'], df_age['성별'])
                male_vals = [age_gender.loc[a, '남'] if a in age_gender.index and '남' in age_gender.columns else 0 for a in age_order]
                female_vals = [age_gender.loc[a, '여'] if a in age_gender.index and '여' in age_gender.columns else 0 for a in age_order]

                fig_pyramid = go.Figure()
                fig_pyramid.add_trace(go.Bar(
                    y=age_order, x=[-v for v in male_vals], name='남성',
                    orientation='h', marker_color=COLORS['light_blue'],
                    text=[str(v) for v in male_vals], textposition='inside',
                    textfont=dict(color='white', size=12),
                ))
                fig_pyramid.add_trace(go.Bar(
                    y=age_order, x=female_vals, name='여성',
                    orientation='h', marker_color=COLORS['pink'],
                    text=[str(v) for v in female_vals], textposition='inside',
                    textfont=dict(color='white', size=12),
                ))
                max_val = max(max(male_vals), max(female_vals))
                fig_pyramid.update_layout(
                    title=dict(text="연령대별 성별 인구 피라미드", font=dict(size=18, color=COLORS['navy'])),
                    barmode='overlay',
                    bargap=0.1,
                    xaxis=dict(
                        range=[-max_val * 1.2, max_val * 1.2],
                        tickvals=[-200, -100, 0, 100, 200],
                        ticktext=['200', '100', '0', '100', '200'],
                        title="인원 수",
                    ),
                    legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='center', x=0.5),
                )
                plotly_layout(fig_pyramid, height=350)
                st.plotly_chart(fig_pyramid, width='stretch')

        with col_right:
            if not df_age.empty:
                bracket_counts = df_age['연령대분류'].value_counts()
                bracket_order = ['청년층 (0-39세)', '장년층 (40-59세)', '노년층 (60세+)']
                bracket_vals = [bracket_counts.get(b, 0) for b in bracket_order]

                fig_bracket = go.Figure(data=[go.Pie(
                    labels=bracket_order,
                    values=bracket_vals,
                    hole=0.5,
                    marker_colors=[COLORS['light_green'], COLORS['light_orange'], COLORS['red']],
                    textinfo='label+percent',
                    textfont_size=12,
                )])
                fig_bracket.update_layout(
                    title=dict(text="연령 분포 현황", font=dict(size=18, color=COLORS['navy'])),
                    showlegend=False,
                )
                plotly_layout(fig_bracket, height=350)
                st.plotly_chart(fig_bracket, width='stretch')

    # =========================================================================
    # 2. 인구통계 분석
    # =========================================================================
    elif menu == "2. 인구통계 분석":
        st.header("2. 인구통계 및 세대 분석")
        st.markdown("교회의 허리인 3040 세대가 얇고, 60대 이상이 두터운 **'역피라미드'** 구조로 가고 있습니다.")

        # 상단 지표 카드
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(metric_card("평균 연령", f"{avg_age:.1f}", "세", "metric-card-orange"), unsafe_allow_html=True)
        with c2:
            st.markdown(metric_card("60세 이상", f"{senior_pct:.1f}", "%", "metric-card-red"), unsafe_allow_html=True)
        with c3:
            youth_pct = (df_age['나이'] < 40).sum() / len(df_age) * 100 if not df_age.empty else 0
            st.markdown(metric_card("3040 이하", f"{youth_pct:.1f}", "%", "metric-card-green"), unsafe_allow_html=True)
        with c4:
            median_age = df_age['나이'].median() if not df_age.empty else 0
            st.markdown(metric_card("중앙값 연령", f"{median_age:.0f}", "세", "metric-card-purple"), unsafe_allow_html=True)

        st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

        # 연령대별 분포 막대
        col_a, col_b = st.columns(2)

        with col_a:
            if not df_age.empty:
                age_order = ['0-9세', '10-19세', '20-29세', '30-39세', '40-49세',
                             '50-59세', '60-69세', '70-79세', '80세+']
                age_dist = df_age['연령대'].value_counts().reindex(age_order, fill_value=0)

                fig_age = go.Figure(data=[go.Bar(
                    x=age_dist.index, y=age_dist.values,
                    marker_color=[COLORS['light_green']]*4 + [COLORS['light_orange']]*2 + [COLORS['red']]*3,
                    text=[f"{v}명" for v in age_dist.values],
                    textposition='outside',
                    textfont=dict(size=12),
                )])
                fig_age.update_layout(
                    title=dict(text="연령대별 회원 분포", font=dict(size=18, color=COLORS['navy'])),
                    xaxis_title="연령대", yaxis_title="인원 수",
                )
                plotly_layout(fig_age, height=400)
                st.plotly_chart(fig_age, width='stretch')

        with col_b:
            if '직분' in df.columns:
                pos_dist = df['직분'].value_counts().head(8)
                fig_pos = go.Figure(data=[go.Bar(
                    y=pos_dist.index[::-1], x=pos_dist.values[::-1],
                    orientation='h',
                    marker_color=COLORS['primary_blue'],
                    text=[f"{v:,}명" for v in pos_dist.values[::-1]],
                    textposition='outside',
                    textfont=dict(size=12),
                )])
                fig_pos.update_layout(
                    title=dict(text="직분별 회원 분포", font=dict(size=18, color=COLORS['navy'])),
                    xaxis_title="인원 수",
                )
                plotly_layout(fig_pos, height=400)
                st.plotly_chart(fig_pos, width='stretch')

        # 하단 행
        col_c, col_d = st.columns(2)

        with col_c:
            if '배우자' in df.columns:
                has_spouse = df['배우자'].notna().sum()
                no_spouse = df['배우자'].isna().sum()
                fig_sp = go.Figure(data=[go.Pie(
                    labels=['배우자 있음', '배우자 없음'],
                    values=[has_spouse, no_spouse],
                    hole=0.5,
                    marker_colors=[COLORS['primary_blue'], COLORS['gray']],
                    textinfo='label+value+percent',
                    textfont_size=13,
                )])
                fig_sp.update_layout(
                    title=dict(text="배우자 유무", font=dict(size=18, color=COLORS['navy'])),
                    showlegend=False,
                )
                plotly_layout(fig_sp, height=350)
                st.plotly_chart(fig_sp, width='stretch')

        with col_d:
            if '신앙세대주' in df.columns:
                is_head = (df['이름'] == df['신앙세대주']).sum()
                is_member = len(df) - is_head
                fig_hh = go.Figure(data=[go.Pie(
                    labels=['신앙세대주', '세대원'],
                    values=[is_head, is_member],
                    hole=0.5,
                    marker_colors=[COLORS['green'], COLORS['light_orange']],
                    textinfo='label+value+percent',
                    textfont_size=13,
                )])
                fig_hh.update_layout(
                    title=dict(text="신앙세대 구성", font=dict(size=18, color=COLORS['navy'])),
                    showlegend=False,
                )
                plotly_layout(fig_hh, height=350)
                st.plotly_chart(fig_hh, width='stretch')

        st.markdown("""
        ### 🔍 분석 포인트
        - **평균 연령**: {avg:.1f}세 — 고령화 진행 중
        - **60세 이상**: {senior:.1f}% (매우 높음)
        - **3040 세대**: {youth:.1f}% (부족)

        **[시사점]**
        - 고령층을 위한 '실버 사역' 강화 필요
        - 3040 젊은 부부를 위한 맞춤형 프로그램 시급
        """.format(avg=avg_age, senior=senior_pct, youth=youth_pct))

    # =========================================================================
    # 3. 성장 추이 분석
    # =========================================================================
    elif menu == "3. 성장 추이 분석":
        st.header("3. 시계열 성장 추이 분석")
        st.markdown("최근 등록 추세가 꺾이고 있으며, 심방 활동이 멈춘 것이 데이터로 확인됩니다.")

        # 상단 카드
        one_year_ago = today - timedelta(days=365)
        six_months_ago = today - timedelta(days=180)
        recent_1y = df_reg[df_reg['등록일_parsed'] >= one_year_ago] if not df_reg.empty else pd.DataFrame()
        recent_6m = df_reg[df_reg['등록일_parsed'] >= six_months_ago] if not df_reg.empty else pd.DataFrame()
        recent_visit_90d = df_visit[df_visit['심방경과일'] < 90] if not df_visit.empty else pd.DataFrame()

        c1, c2, c3, c4, c5 = st.columns(5)
        with c1:
            st.markdown(metric_card("최근 1년 등록", f"{len(recent_1y)}", "명", "metric-card-blue"), unsafe_allow_html=True)
        with c2:
            st.markdown(metric_card("최근 6개월 등록", f"{len(recent_6m)}", "명", "metric-card-orange"), unsafe_allow_html=True)
        with c3:
            st.markdown(metric_card("최근 3개월 심방", f"{len(recent_visit_90d)}", "명", "metric-card-green"), unsafe_allow_html=True)
        with c4:
            st.markdown(metric_card("1년+ 미심방", f"{not_visited_1y:,}", "명", "metric-card-red"), unsafe_allow_html=True)
        with c5:
            st.markdown(metric_card("심방기록 보유", f"{len(df_visit)}", f"명 ({len(df_visit)/len(df)*100:.0f}%)", "metric-card-purple"), unsafe_allow_html=True)

        st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

        # 차트 행 1
        col_a, col_b = st.columns(2)

        with col_a:
            if not df_reg.empty:
                yearly_reg = df_reg['등록년도'].value_counts().sort_index().tail(10)
                fig_yr = go.Figure(data=[go.Bar(
                    x=yearly_reg.index.astype(str), y=yearly_reg.values,
                    marker_color=COLORS['primary_blue'],
                    text=[f"{v}명" for v in yearly_reg.values],
                    textposition='outside', textfont=dict(size=11),
                )])
                fig_yr.update_layout(
                    title=dict(text="연도별 신규 등록 추이 (최근 10년)", font=dict(size=18, color=COLORS['navy'])),
                    xaxis_title="연도", yaxis_title="등록 인원",
                )
                plotly_layout(fig_yr, height=400)
                st.plotly_chart(fig_yr, width='stretch')

        with col_b:
            if not df_reg.empty:
                df_reg['등록년월'] = df_reg['등록일_parsed'].dt.to_period('M')
                two_years_ago = today - timedelta(days=730)
                df_recent = df_reg[df_reg['등록일_parsed'] >= two_years_ago]
                monthly_reg = df_recent.groupby('등록년월').size().sort_index().tail(24)

                months_str = [str(m) for m in monthly_reg.index]
                fig_ml = go.Figure()
                fig_ml.add_trace(go.Scatter(
                    x=months_str, y=monthly_reg.values,
                    mode='lines+markers', name='월별 등록',
                    line=dict(color=COLORS['orange'], width=3),
                    marker=dict(size=7),
                ))
                if len(monthly_reg) >= 3:
                    ma3 = monthly_reg.rolling(window=3).mean()
                    fig_ml.add_trace(go.Scatter(
                        x=months_str, y=ma3.values,
                        mode='lines', name='3개월 이동평균',
                        line=dict(color=COLORS['green'], width=2, dash='dash'),
                    ))
                fig_ml.update_layout(
                    title=dict(text="월별 신규 등록 추이 (최근 24개월)", font=dict(size=18, color=COLORS['navy'])),
                    xaxis_title="년월", yaxis_title="등록 인원",
                    legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='center', x=0.5),
                )
                plotly_layout(fig_ml, height=400)
                st.plotly_chart(fig_ml, width='stretch')

        # 차트 행 2
        col_c, col_d = st.columns(2)

        with col_c:
            if not df_visit.empty:
                def classify_visit(days):
                    if days < 30: return '1개월 이내'
                    elif days < 90: return '3개월 이내'
                    elif days < 180: return '6개월 이내'
                    elif days < 365: return '1년 이내'
                    else: return '1년 이상'

                df_visit['심방경과구분'] = df_visit['심방경과일'].apply(classify_visit)
                period_order = ['1개월 이내', '3개월 이내', '6개월 이내', '1년 이내', '1년 이상']
                visit_period = df_visit['심방경과구분'].value_counts().reindex(period_order, fill_value=0)

                period_colors = [COLORS['green'], COLORS['light_green'], COLORS['light_orange'], COLORS['orange'], COLORS['red']]
                fig_vp = go.Figure(data=[go.Bar(
                    y=visit_period.index, x=visit_period.values,
                    orientation='h',
                    marker_color=period_colors,
                    text=[f"{v}명 ({v/len(df_visit)*100:.1f}%)" for v in visit_period.values],
                    textposition='outside', textfont=dict(size=11),
                )])
                fig_vp.update_layout(
                    title=dict(text="최종심방일 경과 기간별 분포", font=dict(size=18, color=COLORS['navy'])),
                    xaxis_title="회원 수",
                )
                plotly_layout(fig_vp, height=400)
                st.plotly_chart(fig_vp, width='stretch')

        with col_d:
            if not df_visit.empty:
                df_visit['심방년도'] = df_visit['최종심방일_parsed'].dt.year
                yearly_visit = df_visit['심방년도'].value_counts().sort_index().tail(5)

                fig_yv = go.Figure(data=[go.Bar(
                    x=yearly_visit.index.astype(str), y=yearly_visit.values,
                    marker_color=COLORS['teal'],
                    text=[f"{v}명" for v in yearly_visit.values],
                    textposition='outside', textfont=dict(size=11),
                )])
                fig_yv.update_layout(
                    title=dict(text="연도별 심방 현황 (최근 5년)", font=dict(size=18, color=COLORS['navy'])),
                    xaxis_title="연도", yaxis_title="심방 인원",
                )
                plotly_layout(fig_yv, height=400)
                st.plotly_chart(fig_yv, width='stretch')

        st.markdown("""
        ### 📉 추이 분석
        - **신규 등록**: 2024년까지 꾸준했으나 2025년 들어 급격히 감소했습니다.
        - **심방 활동**: 최근 1년간 심방 기록이 거의 전무합니다.

        **[Action Item]**
        - 전도 축제 등을 통한 등록 모멘텀 확보
        - 구역장 중심의 기초 심방 재개
        """)

    # =========================================================================
    # 4. 지리 및 조직 분석
    # =========================================================================
    elif menu == "4. 지리 및 조직 분석":
        st.header("4. 지리적 분포 및 조직 분석")

        tab1, tab2 = st.tabs(["🗺️ 지리적 분포", "👥 조직 구조"])

        # --- 지리 탭 ---
        with tab1:
            st.markdown("후평동을 중심으로 한 거주 분포를 보이며, 아파트 거주 비율이 높습니다.")

            if '주소' in df.columns:
                df_addr = df[df['주소'].notna()].copy()
                df_addr['행정구역'] = df_addr['주소'].apply(extract_district)

                col_a, col_b = st.columns([3, 2])

                with col_a:
                    dist_top15 = df_addr['행정구역'].value_counts().head(15)
                    fig_dist = go.Figure(data=[go.Bar(
                        y=dist_top15.index[::-1], x=dist_top15.values[::-1],
                        orientation='h',
                        marker_color=px.colors.sequential.Blues_r[:len(dist_top15)],
                        text=[f"{v}명 ({v/len(df_addr)*100:.1f}%)" for v in dist_top15.values[::-1]],
                        textposition='outside', textfont=dict(size=11),
                    )])
                    fig_dist.update_layout(
                        title=dict(text="행정구역별 회원 분포 (상위 15개)", font=dict(size=18, color=COLORS['navy'])),
                        xaxis_title="회원 수",
                    )
                    plotly_layout(fig_dist, height=500)
                    st.plotly_chart(fig_dist, width='stretch')

                with col_b:
                    def region_type(addr):
                        if pd.isna(addr): return '정보없음'
                        if '면' in str(addr): return '외곽(면)'
                        elif '동' in str(addr): return '도심(동)'
                        return '기타'

                    df_addr['지역유형'] = df_addr['주소'].apply(region_type)
                    rt_dist = df_addr['지역유형'].value_counts()

                    fig_rt = go.Figure(data=[go.Pie(
                        labels=rt_dist.index, values=rt_dist.values,
                        hole=0.45,
                        marker_colors=[COLORS['primary_blue'], COLORS['orange'], COLORS['light_green']],
                        textinfo='label+value+percent', textfont_size=13,
                    )])
                    fig_rt.update_layout(
                        title=dict(text="지역 유형별 분포", font=dict(size=18, color=COLORS['navy'])),
                        showlegend=False,
                    )
                    plotly_layout(fig_rt, height=350)
                    st.plotly_chart(fig_rt, width='stretch')

                    # 성별 분포 (상위 행정구역)
                    if '성별' in df_addr.columns:
                        top8 = dist_top15.head(8).index
                        df_top8 = df_addr[df_addr['행정구역'].isin(top8)]
                        dg = pd.crosstab(df_top8['행정구역'], df_top8['성별'])

                        fig_dg = go.Figure()
                        if '남' in dg.columns:
                            fig_dg.add_trace(go.Bar(x=dg.index, y=dg['남'], name='남성', marker_color=COLORS['light_blue']))
                        if '여' in dg.columns:
                            fig_dg.add_trace(go.Bar(x=dg.index, y=dg['여'], name='여성', marker_color=COLORS['pink']))
                        fig_dg.update_layout(
                            title=dict(text="주요 지역별 성별 분포", font=dict(size=16, color=COLORS['navy'])),
                            barmode='group',
                            legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='center', x=0.5),
                        )
                        plotly_layout(fig_dg, height=350)
                        st.plotly_chart(fig_dg, width='stretch')

                st.info("💡 **전략**: 후평동 지역 집중 전도 및 아파트 단지별 구역 모임 활성화")

        # --- 조직 탭 ---
        with tab2:
            st.markdown("직분자 비율이 안정적입니다. 이들을 '사역의 주체'로 세우는 것이 부흥의 열쇠입니다.")

            if '구역' in df.columns:
                df_org = df[df['구역'].notna()].copy()
                df_org['교구'] = df_org['구역'].apply(extract_kyogu)
                df_org['지역'] = df_org['구역'].apply(extract_jiyeok)
                df_org = df_org[df_org['교구'].notna()]

                col_a, col_b = st.columns(2)

                with col_a:
                    kyogu_dist = df_org['교구'].value_counts().sort_index()
                    fig_kg = go.Figure(data=[go.Bar(
                        x=kyogu_dist.index, y=kyogu_dist.values,
                        marker_color=px.colors.sequential.Blues[3:3+len(kyogu_dist)],
                        text=[f"{v}명<br>({v/len(df_org)*100:.1f}%)" for v in kyogu_dist.values],
                        textposition='outside', textfont=dict(size=11),
                    )])
                    fig_kg.update_layout(
                        title=dict(text="교구별 회원 분포", font=dict(size=18, color=COLORS['navy'])),
                        xaxis_title="교구", yaxis_title="회원 수",
                    )
                    plotly_layout(fig_kg, height=400)
                    st.plotly_chart(fig_kg, width='stretch')

                with col_b:
                    jiyeok_dist = df_org['지역'].value_counts().head(12)
                    fig_jy = go.Figure(data=[go.Bar(
                        y=jiyeok_dist.index[::-1], x=jiyeok_dist.values[::-1],
                        orientation='h',
                        marker_color=COLORS['green'],
                        text=[f"{v}명" for v in jiyeok_dist.values[::-1]],
                        textposition='outside', textfont=dict(size=11),
                    )])
                    fig_jy.update_layout(
                        title=dict(text="지역별 회원 분포 (상위 12개)", font=dict(size=18, color=COLORS['navy'])),
                        xaxis_title="회원 수",
                    )
                    plotly_layout(fig_jy, height=400)
                    st.plotly_chart(fig_jy, width='stretch')

                # 교구별 성별 + 구역 규모
                col_c, col_d = st.columns(2)

                with col_c:
                    if '성별' in df_org.columns:
                        kg_gender = pd.crosstab(df_org['교구'], df_org['성별'])
                        fig_kgg = go.Figure()
                        if '남' in kg_gender.columns:
                            fig_kgg.add_trace(go.Bar(x=kg_gender.index, y=kg_gender['남'], name='남성', marker_color=COLORS['light_blue']))
                        if '여' in kg_gender.columns:
                            fig_kgg.add_trace(go.Bar(x=kg_gender.index, y=kg_gender['여'], name='여성', marker_color=COLORS['pink']))
                        fig_kgg.update_layout(
                            title=dict(text="교구별 성별 분포", font=dict(size=18, color=COLORS['navy'])),
                            barmode='group',
                            legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='center', x=0.5),
                        )
                        plotly_layout(fig_kgg, height=380)
                        st.plotly_chart(fig_kgg, width='stretch')

                with col_d:
                    guyeok_sizes = df_org.groupby('구역').size()
                    def classify_size(c):
                        if c < 10: return '10명 미만'
                        elif c < 20: return '10-19명'
                        elif c < 30: return '20-29명'
                        elif c < 40: return '30-39명'
                        else: return '40명 이상'

                    size_labels = ['10명 미만', '10-19명', '20-29명', '30-39명', '40명 이상']
                    size_dist = guyeok_sizes.apply(classify_size).value_counts().reindex(size_labels, fill_value=0)
                    size_colors = [COLORS['red'], COLORS['orange'], COLORS['light_orange'], COLORS['green'], COLORS['primary_blue']]

                    fig_sz = go.Figure(data=[go.Pie(
                        labels=size_dist.index, values=size_dist.values,
                        marker_colors=size_colors,
                        textinfo='label+value+percent', textfont_size=12,
                    )])
                    fig_sz.update_layout(
                        title=dict(text="구역 규모별 분포", font=dict(size=18, color=COLORS['navy'])),
                        showlegend=False,
                    )
                    plotly_layout(fig_sz, height=380)
                    st.plotly_chart(fig_sz, width='stretch')

                st.info("💡 **전략**: 1,000여 명의 집사/권사님들을 '1인 1사역'으로 초대")

    # =========================================================================
    # 5. 부흥 전략
    # =========================================================================
    elif menu == "5. 부흥 전략 (Roadmap)":
        st.header("5. 부흥을 위한 3대 전략 (Strategic Roadmap)")
        st.markdown("### 🚀 다시 뛰는 춘천순복음교회")

        with st.expander("📌 전략 1: 심방의 회복 - \"찾아가는 목회\"", expanded=True):
            st.markdown("""
            - **목표**: 연내 전 성도 1회 이상 심방 완료
            - **실행 방안**:
                1. **구역장 심방 권한 강화**: 구역장이 1차 심방을 수행하고 보고하는 체계 확립.
                2. **'심방의 날' 선포**: 매주 수요일/금요일을 집중 심방 기간으로 운영.
                3. **우선순위 타겟팅**: 장기 미심방자 > 환우 > 새가족 순으로 체계적 접근.
            """)

        with st.expander("📌 전략 2: 전도의 생활화 - \"111 운동\"", expanded=True):
            st.markdown("""
            - **목표**: 1인 1명 1년에 전도하기
            - **실행 방안**:
                1. **관계 전도**: 성도들의 가족, 이웃(인도자 데이터 활용)을 1차 대상으로 설정.
                2. **문화 전도**: 지역 주민을 위한 문화 행사(음악회, 바자회)를 통해 문턱 낮추기.
                3. **새가족 정착**: 등록 후 4주간 집중 케어 시스템(멘토 지정) 가동.
            """)

        with st.expander("📌 전략 3: 다음 세대 육성 - \"미래를 심는 교회\"", expanded=True):
            st.markdown("""
            - **목표**: 청년부 300명, 교회학교 500명 달성
            - **실행 방안**:
                1. **청년 창업/취업 지원 센터**: 교회의 인적 자원을 활용한 멘토링.
                2. **3040 부부 학교**: 젊은 부부들이 교회에 정착할 수 있는 커뮤니티 제공.
                3. **디지털 소통 강화**: 유튜브, SNS를 통한 젊은 감각의 소통 채널 확장.
            """)

if __name__ == "__main__":
    main()
