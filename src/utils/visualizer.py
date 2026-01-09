"""
可視化ユーティリティモジュール
"""
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class Visualizer:
    """Plotlyを使用してグラフを作成するクラス"""
    
    # カラーパレット
    COLORS = {
        'primary': '#1f77b4',
        'success': '#2ca02c',
        'warning': '#ff7f0e',
        'danger': '#d62728',
        'info': '#17becf',
        'pass': '#90EE90',
        'fail': '#FFB6C1'
    }
    
    def __init__(self):
        """可視化ツールを初期化"""
        pass
    
    def create_score_donut_chart(self, score_result: Dict) -> go.Figure:
        """
        総合スコアを円グラフ（ドーナツチャート）で表示
        
        Args:
            score_result: スコアリング結果
            
        Returns:
            Plotlyの図オブジェクト
        """
        total_score = score_result['total_score']
        max_score = score_result['max_score']
        remaining_score = max_score - total_score
        
        # 色を決定（スコアに応じて）
        if total_score >= 80:
            color = self.COLORS['success']
        elif total_score >= 60:
            color = self.COLORS['info']
        elif total_score >= 40:
            color = self.COLORS['warning']
        else:
            color = self.COLORS['danger']
        
        fig = go.Figure(data=[go.Pie(
            labels=['獲得スコア', '残りスコア'],
            values=[total_score, remaining_score],
            hole=0.6,
            marker=dict(colors=[color, '#E8E8E8']),
            textinfo='none',
            hovertemplate='%{label}: %{value}点<extra></extra>'
        )])
        
        # 中央にスコアを表示
        fig.add_annotation(
            text=f"{total_score:.0f}",
            x=0.5, y=0.5,
            font=dict(size=60, color=color, family='Arial Black'),
            showarrow=False
        )
        
        fig.add_annotation(
            text=f"/ {max_score}点",
            x=0.5, y=0.35,
            font=dict(size=20, color='gray'),
            showarrow=False
        )
        
        fig.update_layout(
            showlegend=False,
            margin=dict(t=40, b=40, l=40, r=40),
            height=350,
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            title=dict(
                text=f"総合スコア - {score_result.get('company_name', '')}",
                x=0.5,
                xanchor='center',
                font=dict(size=20, color='#333')
            )
        )
        
        return fig
    
    def create_score_breakdown_chart(self, score_result: Dict) -> go.Figure:
        """
        各項目のスコア内訳を横棒グラフで表示
        
        Args:
            score_result: スコアリング結果
            
        Returns:
            Plotlyの図オブジェクト
        """
        scores = score_result['scores']
        details = score_result['details']
        
        # ラベルマッピング
        label_map = {
            'revenue': '経常収益',
            'eps': 'EPS',
            'total_assets': '総資産',
            'operating_cf': '営業CF',
            'cash': '現金等',
            'roe': 'ROE',
            'equity_ratio': '自己資本比率',
            'dividend': '配当',
            'payout_ratio': '配当性向'
        }
        
        items = []
        obtained_scores = []
        max_scores = []
        colors = []
        
        for key, score in scores.items():
            items.append(label_map.get(key, key))
            obtained_scores.append(score)
            max_score = details[key]['max_score']
            max_scores.append(max_score)
            
            # 合格/不合格で色を変える
            if details[key]['passed']:
                colors.append(self.COLORS['pass'])
            else:
                colors.append(self.COLORS['fail'])
        
        fig = go.Figure()
        
        # 最大スコア（背景）
        fig.add_trace(go.Bar(
            y=items,
            x=max_scores,
            orientation='h',
            marker=dict(color='#E8E8E8'),
            name='最大スコア',
            text=[f'{s}点' for s in max_scores],
            textposition='inside',
            hovertemplate='%{y}<br>最大: %{x}点<extra></extra>'
        ))
        
        # 獲得スコア
        fig.add_trace(go.Bar(
            y=items,
            x=obtained_scores,
            orientation='h',
            marker=dict(color=colors),
            name='獲得スコア',
            text=[f'{s}点' for s in obtained_scores],
            textposition='inside',
            hovertemplate='%{y}<br>獲得: %{x}点<extra></extra>'
        ))
        
        fig.update_layout(
            barmode='overlay',
            title='各項目のスコア内訳',
            xaxis_title='スコア',
            yaxis_title='',
            height=500,
            showlegend=True,
            legend=dict(
                orientation='h',
                yanchor='bottom',
                y=1.02,
                xanchor='right',
                x=1
            ),
            margin=dict(l=150)
        )
        
        return fig
    
    def create_financial_trend_chart(self, df: pd.DataFrame, title: str, 
                                    y_label: str = '値', show_zero_line: bool = True) -> go.Figure:
        """
        財務指標の推移を折れ線グラフで表示
        
        Args:
            df: 年度と値のDataFrame
            title: グラフタイトル
            y_label: Y軸のラベル
            show_zero_line: ゼロラインを表示するか
            
        Returns:
            Plotlyの図オブジェクト
        """
        if df is None or df.empty:
            # データがない場合は空のグラフ
            fig = go.Figure()
            fig.add_annotation(
                text='データがありません',
                x=0.5, y=0.5,
                xref='paper', yref='paper',
                showarrow=False,
                font=dict(size=20, color='gray')
            )
            fig.update_layout(
                title=title,
                height=300,
                xaxis=dict(visible=False),
                yaxis=dict(visible=False)
            )
            return fig
        
        fig = go.Figure()
        
        # 折れ線グラフ
        fig.add_trace(go.Scatter(
            x=df['year'],
            y=df['value'],
            mode='lines+markers',
            line=dict(color=self.COLORS['primary'], width=3),
            marker=dict(size=8, color=self.COLORS['primary']),
            hovertemplate='%{x}<br>%{y:,.2f}<extra></extra>'
        ))
        
        fig.update_layout(
            title=title,
            xaxis_title='年度',
            yaxis_title=y_label,
            height=300,
            hovermode='x unified',
            showlegend=False,
            margin=dict(l=60, r=40, t=60, b=40)
        )
        
        if show_zero_line:
            fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
        
        return fig
    
    def create_comparison_chart(self, current: Dict, previous: Dict) -> go.Figure:
        """
        前回との比較チャートを作成
        
        Args:
            current: 今回の分析結果
            previous: 前回の分析結果
            
        Returns:
            Plotlyの図オブジェクト
        """
        categories = list(current['scores'].keys())
        current_scores = [current['scores'][k] for k in categories]
        previous_scores = [previous['scores'][k] for k in categories]
        
        label_map = {
            'revenue': '経常収益',
            'eps': 'EPS',
            'total_assets': '総資産',
            'operating_cf': '営業CF',
            'cash': '現金等',
            'roe': 'ROE',
            'equity_ratio': '自己資本比率',
            'dividend': '配当',
            'payout_ratio': '配当性向'
        }
        
        labels = [label_map.get(k, k) for k in categories]
        
        fig = go.Figure()
        
        fig.add_trace(go.Bar(
            y=labels,
            x=previous_scores,
            orientation='h',
            name='前回',
            marker=dict(color='lightblue'),
            text=[f'{s}点' for s in previous_scores],
            textposition='inside'
        ))
        
        fig.add_trace(go.Bar(
            y=labels,
            x=current_scores,
            orientation='h',
            name='今回',
            marker=dict(color=self.COLORS['primary']),
            text=[f'{s}点' for s in current_scores],
            textposition='inside'
        ))
        
        fig.update_layout(
            barmode='group',
            title='前回との比較',
            xaxis_title='スコア',
            yaxis_title='',
            height=450,
            legend=dict(
                orientation='h',
                yanchor='bottom',
                y=1.02,
                xanchor='right',
                x=1
            ),
            margin=dict(l=150)
        )
        
        return fig
    
    def create_ranking_table(self, ranking_df: pd.DataFrame) -> go.Figure:
        """
        ランキングテーブルを作成
        
        Args:
            ranking_df: ランキングデータ
            
        Returns:
            Plotlyの図オブジェクト
        """
        if ranking_df.empty:
            fig = go.Figure()
            fig.add_annotation(
                text='ランキングデータがありません',
                x=0.5, y=0.5,
                xref='paper', yref='paper',
                showarrow=False,
                font=dict(size=20, color='gray')
            )
            fig.update_layout(height=300)
            return fig
        
        # ランクに応じて色を設定
        colors = []
        for rank in ranking_df['rank']:
            if rank == 1:
                colors.append('#FFD700')  # 金
            elif rank == 2:
                colors.append('#C0C0C0')  # 銀
            elif rank == 3:
                colors.append('#CD7F32')  # 銅
            else:
                colors.append('white')
        
        fig = go.Figure(data=[go.Table(
            header=dict(
                values=['<b>順位</b>', '<b>銘柄コード</b>', '<b>企業名</b>', '<b>スコア</b>'],
                fill_color=self.COLORS['primary'],
                font=dict(color='white', size=14),
                align='center',
                height=40
            ),
            cells=dict(
                values=[
                    ranking_df['rank'],
                    ranking_df['stock_code'],
                    ranking_df['company_name'],
                    ranking_df['total_score'].round(1)
                ],
                fill_color=[colors],
                align=['center', 'center', 'left', 'center'],
                font=dict(size=12),
                height=35
            )
        )])
        
        fig.update_layout(
            title='月間ランキング',
            height=min(600, 100 + len(ranking_df) * 35),
            margin=dict(l=20, r=20, t=60, b=20)
        )
        
        return fig
    
    def create_stock_price_chart(self, df: pd.DataFrame, ticker: str, 
                                timeframe: str = '1y') -> go.Figure:
        """
        株価チャートを作成
        
        Args:
            df: 株価データのDataFrame
            ticker: ティッカーシンボル
            timeframe: 時間軸
            
        Returns:
            Plotlyの図オブジェクト
        """
        if df is None or df.empty:
            fig = go.Figure()
            fig.add_annotation(
                text='株価データがありません',
                x=0.5, y=0.5,
                xref='paper', yref='paper',
                showarrow=False,
                font=dict(size=20, color='gray')
            )
            fig.update_layout(
                title=f'{ticker} - 株価チャート',
                height=400
            )
            return fig
        
        fig = go.Figure()
        
        # ローソク足チャート
        fig.add_trace(go.Candlestick(
            x=df.index,
            open=df['Open'],
            high=df['High'],
            low=df['Low'],
            close=df['Close'],
            name='株価',
            increasing_line_color=self.COLORS['success'],
            decreasing_line_color=self.COLORS['danger']
        ))
        
        # 出来高（サブプロット的に表示）
        fig.add_trace(go.Bar(
            x=df.index,
            y=df['Volume'],
            name='出来高',
            marker=dict(color='rgba(128, 128, 128, 0.3)'),
            yaxis='y2'
        ))
        
        fig.update_layout(
            title=f'{ticker} - 株価チャート ({timeframe})',
            xaxis_title='日付',
            yaxis_title='株価 (円)',
            yaxis2=dict(
                title='出来高',
                overlaying='y',
                side='right',
                showgrid=False
            ),
            height=500,
            hovermode='x unified',
            xaxis_rangeslider_visible=False,
            margin=dict(l=60, r=80, t=80, b=60)
        )
        
        return fig


# テスト用
if __name__ == "__main__":
    import numpy as np
    
    visualizer = Visualizer()
    
    # サンプルデータでテスト
    sample_result = {
        'total_score': 75.0,
        'max_score': 100,
        'company_name': 'テスト株式会社',
        'scores': {
            'revenue': 15,
            'eps': 15,
            'total_assets': 10,
            'operating_cf': 0,
            'cash': 10,
            'roe': 10,
            'equity_ratio': 10,
            'dividend': 5,
            'payout_ratio': 0
        },
        'details': {
            'revenue': {'passed': True, 'max_score': 15},
            'eps': {'passed': True, 'max_score': 15},
            'total_assets': {'passed': True, 'max_score': 10},
            'operating_cf': {'passed': False, 'max_score': 10},
            'cash': {'passed': True, 'max_score': 10},
            'roe': {'passed': True, 'max_score': 10},
            'equity_ratio': {'passed': True, 'max_score': 10},
            'dividend': {'passed': False, 'max_score': 10},
            'payout_ratio': {'passed': False, 'max_score': 10}
        }
    }
    
    # ドーナツチャート
    fig1 = visualizer.create_score_donut_chart(sample_result)
    fig1.write_html('/tmp/donut_chart.html')
    print("ドーナツチャート生成完了")
    
    # スコア内訳チャート
    fig2 = visualizer.create_score_breakdown_chart(sample_result)
    fig2.write_html('/tmp/breakdown_chart.html')
    print("内訳チャート生成完了")
    
    # 財務トレンドチャート
    df = pd.DataFrame({
        'year': ['2019', '2020', '2021', '2022', '2023'],
        'value': [1000, 1200, 1500, 1800, 2100]
    })
    fig3 = visualizer.create_financial_trend_chart(df, '売上高推移', 'billion yen')
    fig3.write_html('/tmp/trend_chart.html')
    print("トレンドチャート生成完了")
