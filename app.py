"""
株最強分析くん - Streamlitメインアプリケーション
"""
import streamlit as st
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import sys
from pathlib import Path

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent))

from src.scrapers.irbank_scraper import IRBankScraper
from src.analyzers.scoring_engine import ScoringEngine
from src.utils.database import Database
from src.utils.visualizer import Visualizer

# ページ設定
st.set_page_config(
    page_title="株最強分析くん 📈",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# カスタムCSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        padding: 1rem 0;
    }
    .sub-header {
        font-size: 1.5rem;
        color: #666;
        text-align: center;
        padding-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .pass-badge {
        background-color: #90EE90;
        color: #006400;
        padding: 0.25rem 0.75rem;
        border-radius: 1rem;
        font-weight: bold;
    }
    .fail-badge {
        background-color: #FFB6C1;
        color: #8B0000;
        padding: 0.25rem 0.75rem;
        border-radius: 1rem;
        font-weight: bold;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 2rem;
    }
</style>
""", unsafe_allow_html=True)

# 初期化
@st.cache_resource
def init_components():
    """コンポーネントを初期化"""
    scraper = IRBankScraper(delay=2.0)
    engine = ScoringEngine()
    db = Database()
    visualizer = Visualizer()
    return scraper, engine, db, visualizer

scraper, engine, db, visualizer = init_components()

# セッション状態の初期化
if 'current_result' not in st.session_state:
    st.session_state.current_result = None
if 'current_stock_code' not in st.session_state:
    st.session_state.current_stock_code = None
if 'financial_data' not in st.session_state:
    st.session_state.financial_data = None


def get_stock_price_data(stock_code: str, period: str = '1y') -> pd.DataFrame:
    """yfinanceで株価データを取得"""
    try:
        ticker = f"{stock_code}.T"  # 東京証券取引所
        stock = yf.Ticker(ticker)
        df = stock.history(period=period)
        return df
    except Exception as e:
        st.error(f"株価データ取得エラー: {e}")
        return pd.DataFrame()


def analyze_stock(stock_code: str):
    """銘柄を分析"""
    with st.spinner('📊 財務データを取得中...'):
        # IRBANKからデータ取得
        financial_data = scraper.get_company_data(stock_code)
        
        if financial_data is None:
            st.error(f"❌ 銘柄コード {stock_code} のデータを取得できませんでした。")
            return
        
        st.session_state.financial_data = financial_data
        
    with st.spinner('🔍 財務分析を実行中...'):
        # スコアを計算
        score_result = engine.calculate_total_score(financial_data)
        st.session_state.current_result = score_result
        st.session_state.current_stock_code = stock_code
        
        # データベースに保存
        db.save_analysis(score_result)
        
    st.success(f"✅ 分析完了！ {financial_data['company_name']} のスコアは {score_result['total_score']:.0f}/100点です。")


def display_score_section(result: dict):
    """スコアセクションを表示"""
    st.markdown("<h2 style='text-align: center;'>📊 総合評価</h2>", unsafe_allow_html=True)
    
    # ドーナツチャートを表示
    fig_donut = visualizer.create_score_donut_chart(result)
    st.plotly_chart(fig_donut, use_container_width=True)
    
    # スコア評価コメント
    score = result['total_score']
    if score >= 80:
        st.success("🌟 **優秀企業**：非常に健全な財務状況です！")
    elif score >= 60:
        st.info("👍 **良好企業**：概ね良好な財務状況です。")
    elif score >= 40:
        st.warning("⚠️ **要注意企業**：一部に懸念点があります。")
    else:
        st.error("🚨 **警戒企業**：財務状況に問題があります。")


def display_detail_section(result: dict):
    """詳細セクションを表示"""
    st.markdown("<h2 style='text-align: center;'>📋 詳細評価</h2>", unsafe_allow_html=True)
    
    # スコア内訳チャート
    fig_breakdown = visualizer.create_score_breakdown_chart(result)
    st.plotly_chart(fig_breakdown, use_container_width=True)
    
    # 各項目の詳細
    st.markdown("### 📝 評価項目の詳細")
    
    details = result['details']
    label_map = {
        'revenue': '📊 経常収益（売上高）',
        'eps': '💰 EPS（1株利益）',
        'total_assets': '🏦 総資産',
        'operating_cf': '💵 営業キャッシュフロー',
        'cash': '💎 現金・現金等価物',
        'roe': '📈 ROE（自己資本利益率）',
        'equity_ratio': '🛡️ 自己資本比率',
        'dividend': '🎁 1株配当',
        'payout_ratio': '📉 配当性向'
    }
    
    criteria_map = {
        'revenue': '直近3〜5年で右肩上がり',
        'eps': '直近3〜5年で右肩上がり',
        'total_assets': '右肩上がりで増加',
        'operating_cf': '常にプラスかつ増加傾向',
        'cash': '減少せず、積み上がっている',
        'roe': '7%以上を維持',
        'equity_ratio': '50%以上を確保',
        'dividend': '非減配（維持または増配）かつ右肩上がり',
        'payout_ratio': '40%以下に抑えている'
    }
    
    for key in ['revenue', 'eps', 'total_assets', 'operating_cf', 'cash', 'roe', 'equity_ratio', 'dividend', 'payout_ratio']:
        detail = details[key]
        with st.expander(f"{label_map[key]} - {'✅ 合格' if detail['passed'] else '❌ 不合格'}"):
            col1, col2 = st.columns([1, 3])
            
            with col1:
                st.metric(
                    "スコア",
                    f"{result['scores'][key]}/{detail['max_score']}点"
                )
            
            with col2:
                st.write(f"**評価基準**: {criteria_map[key]}")
                st.write(f"**評価結果**: {detail['message']}")
                
                # データが存在する場合はグラフ表示
                if detail['data'] is not None and not detail['data'].empty:
                    fig = visualizer.create_financial_trend_chart(
                        detail['data'],
                        f"{label_map[key]}の推移",
                        y_label='値'
                    )
                    st.plotly_chart(fig, use_container_width=True)


def display_stock_price_section(stock_code: str):
    """株価セクションを表示"""
    st.markdown("<h2 style='text-align: center;'>📈 株価チャート</h2>", unsafe_allow_html=True)
    
    # タイムフレーム選択
    timeframe_options = {
        '5日': '5d',
        '1ヶ月': '1mo',
        '3ヶ月': '3mo',
        '6ヶ月': '6mo',
        '1年': '1y',
        '3年': '3y',
        '5年': '5y',
        '全期間': 'max'
    }
    
    selected_timeframe = st.selectbox(
        '表示期間を選択',
        options=list(timeframe_options.keys()),
        index=4  # デフォルトは1年
    )
    
    period = timeframe_options[selected_timeframe]
    
    with st.spinner('📊 株価データを取得中...'):
        df = get_stock_price_data(stock_code, period)
        
        if not df.empty:
            fig = visualizer.create_stock_price_chart(df, stock_code, selected_timeframe)
            st.plotly_chart(fig, use_container_width=True)
            
            # 現在の株価情報
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("現在値", f"¥{df['Close'].iloc[-1]:,.0f}")
            with col2:
                change = df['Close'].iloc[-1] - df['Close'].iloc[-2]
                change_pct = (change / df['Close'].iloc[-2]) * 100
                st.metric("前日比", f"¥{change:,.0f}", f"{change_pct:+.2f}%")
            with col3:
                st.metric("期間高値", f"¥{df['High'].max():,.0f}")
            with col4:
                st.metric("期間安値", f"¥{df['Low'].min():,.0f}")
        else:
            st.warning("株価データを取得できませんでした。")


def display_history_section():
    """履歴セクションを表示"""
    st.markdown("<h2 style='text-align: center;'>📜 分析履歴</h2>", unsafe_allow_html=True)
    
    history_df = db.get_analysis_history(limit=50)
    
    if not history_df.empty:
        st.dataframe(
            history_df,
            column_config={
                "id": "ID",
                "stock_code": "銘柄コード",
                "company_name": "企業名",
                "total_score": st.column_config.NumberColumn(
                    "スコア",
                    format="%.1f点"
                ),
                "analysis_date": st.column_config.DatetimeColumn(
                    "分析日時",
                    format="YYYY-MM-DD HH:mm"
                )
            },
            hide_index=True,
            use_container_width=True
        )
        
        # 前回との比較
        if st.session_state.current_stock_code:
            comparison = db.compare_scores(st.session_state.current_stock_code)
            if comparison:
                st.markdown("### 🔄 前回との比較")
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("前回スコア", f"{comparison['previous']['total_score']:.1f}点")
                with col2:
                    st.metric("今回スコア", f"{comparison['current']['total_score']:.1f}点")
                with col3:
                    diff = comparison['score_diff']
                    st.metric("差分", f"{diff:+.1f}点", delta=f"{diff:+.1f}")
                
                # 比較グラフ
                fig = visualizer.create_comparison_chart(
                    comparison['current'],
                    comparison['previous']
                )
                st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("分析履歴がありません。最初の銘柄を分析してみましょう！")


def display_ranking_section():
    """ランキングセクションを表示"""
    st.markdown("<h2 style='text-align: center;'>🏆 月刊ランキング</h2>", unsafe_allow_html=True)
    
    # 月選択
    available_months = db.get_available_months()
    if available_months:
        current_month = datetime.now().strftime("%Y-%m")
        if current_month not in available_months:
            available_months.insert(0, current_month)
        
        selected_month = st.selectbox(
            '表示月を選択',
            options=available_months,
            format_func=lambda x: f"{x.split('-')[0]}年{x.split('-')[1]}月"
        )
    else:
        selected_month = datetime.now().strftime("%Y-%m")
    
    # ランキング取得
    ranking_df = db.get_monthly_ranking(selected_month, limit=50)
    
    if not ranking_df.empty:
        # テーブル表示
        fig = visualizer.create_ranking_table(ranking_df)
        st.plotly_chart(fig, use_container_width=True)
        
        # 統計情報
        st.markdown("### 📊 統計情報")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("分析銘柄数", f"{len(ranking_df)}社")
        with col2:
            st.metric("平均スコア", f"{ranking_df['total_score'].mean():.1f}点")
        with col3:
            st.metric("最高スコア", f"{ranking_df['total_score'].max():.1f}点")
    else:
        st.info(f"{selected_month.split('-')[0]}年{selected_month.split('-')[1]}月のランキングデータがありません。")


# ===== メインUI =====

# ヘッダー
st.markdown('<div class="main-header">株最強分析くん 📈</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">IRBANKの財務データを分析して100点満点でスコアリング</div>', unsafe_allow_html=True)

# サイドバー
with st.sidebar:
    st.header("🔍 銘柄分析")
    
    stock_code_input = st.text_input(
        "銘柄コードを入力",
        placeholder="例: 7203",
        help="4桁の銘柄コードを入力してください"
    )
    
    analyze_button = st.button("📊 分析開始", type="primary", use_container_width=True)
    
    if analyze_button and stock_code_input:
        if stock_code_input.isdigit() and len(stock_code_input) == 4:
            analyze_stock(stock_code_input)
        else:
            st.error("⚠️ 4桁の数字を入力してください")
    
    st.markdown("---")
    
    # 最近の分析履歴
    st.subheader("📜 最近の分析")
    recent_history = db.get_analysis_history(limit=10)
    if not recent_history.empty:
        for _, row in recent_history.iterrows():
            if st.button(
                f"{row['stock_code']} - {row['company_name']}\n{row['total_score']:.0f}点",
                key=f"history_{row['id']}",
                use_container_width=True
            ):
                analyze_stock(row['stock_code'])
    else:
        st.info("履歴なし")
    
    st.markdown("---")
    st.markdown("""
    ### ℹ️ 使い方
    1. 銘柄コード（4桁）を入力
    2. 「分析開始」をクリック
    3. 結果を確認
    
    ### 📋 評価項目
    - 経常収益（15点）
    - EPS（15点）
    - 総資産（10点）
    - 営業CF（10点）
    - 現金等（10点）
    - ROE（10点）
    - 自己資本比率（10点）
    - 配当（10点）
    - 配当性向（10点）
    
    **合計100点満点**
    """)

# メインコンテンツ
if st.session_state.current_result:
    result = st.session_state.current_result
    
    # タブでセクションを分割
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 総合評価",
        "📋 詳細分析",
        "📈 株価チャート",
        "📜 履歴",
        "🏆 ランキング"
    ])
    
    with tab1:
        display_score_section(result)
    
    with tab2:
        display_detail_section(result)
    
    with tab3:
        if st.session_state.current_stock_code:
            display_stock_price_section(st.session_state.current_stock_code)
    
    with tab4:
        display_history_section()
    
    with tab5:
        display_ranking_section()
else:
    # 初期画面
    st.info("👈 左のサイドバーから銘柄コードを入力して分析を開始してください")
    
    # ランキングを表示
    st.markdown("---")
    display_ranking_section()
    
    # 最近の分析一覧
    st.markdown("---")
    display_history_section()

# フッター
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: gray; padding: 2rem 0;'>
    <p>株最強分析くん v1.0.0 | データ提供: IRBANK & Yahoo Finance</p>
    <p>⚠️ 本ツールの分析結果は参考情報です。投資判断は自己責任で行ってください。</p>
</div>
""", unsafe_allow_html=True)
