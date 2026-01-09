"""
財務分析・スコアリングエンジン
"""
import pandas as pd
import numpy as np
from typing import Dict, Tuple
import logging

logger = logging.getLogger(__name__)


class ScoringEngine:
    """財務データを分析し、100点満点でスコアを算出するクラス"""
    
    # 各評価項目の配点
    SCORING_WEIGHTS = {
        'revenue': 15,           # 経常収益
        'eps': 15,              # EPS
        'total_assets': 10,     # 総資産
        'operating_cf': 10,     # 営業CF
        'cash': 10,             # 現金等
        'roe': 10,              # ROE
        'equity_ratio': 10,     # 自己資本比率
        'dividend': 10,         # 配当
        'payout_ratio': 10      # 配当性向
    }
    
    # 評価基準
    ROE_THRESHOLD = 7.0          # ROE基準値（%）
    EQUITY_RATIO_THRESHOLD = 50.0 # 自己資本比率基準値（%）
    PAYOUT_RATIO_THRESHOLD = 40.0 # 配当性向基準値（%）
    
    def __init__(self):
        """スコアリングエンジンを初期化"""
        pass
    
    def calculate_total_score(self, financial_data: Dict) -> Dict:
        """
        総合スコアを計算
        
        Args:
            financial_data: IRBankScraperから取得した財務データ
            
        Returns:
            スコア詳細を含む辞書
        """
        scores = {}
        details = {}
        
        # 各項目を評価
        scores['revenue'], details['revenue'] = self._score_revenue(financial_data.get('revenue'))
        scores['eps'], details['eps'] = self._score_eps(financial_data.get('eps'))
        scores['total_assets'], details['total_assets'] = self._score_total_assets(financial_data.get('total_assets'))
        scores['operating_cf'], details['operating_cf'] = self._score_operating_cf(financial_data.get('operating_cf'))
        scores['cash'], details['cash'] = self._score_cash(financial_data.get('cash'))
        scores['roe'], details['roe'] = self._score_roe(financial_data.get('roe'))
        scores['equity_ratio'], details['equity_ratio'] = self._score_equity_ratio(financial_data.get('equity_ratio'))
        scores['dividend'], details['dividend'] = self._score_dividend(financial_data.get('dividend'))
        scores['payout_ratio'], details['payout_ratio'] = self._score_payout_ratio(financial_data.get('payout_ratio'))
        
        # 総合点を計算
        total_score = sum(scores.values())
        
        return {
            'total_score': total_score,
            'max_score': 100,
            'scores': scores,
            'details': details,
            'stock_code': financial_data.get('stock_code'),
            'company_name': financial_data.get('company_name')
        }
    
    def _check_increasing_trend(self, df: pd.DataFrame, years: int = 3) -> Tuple[bool, str]:
        """
        データが右肩上がりかチェック
        
        Args:
            df: 年度と値のDataFrame
            years: チェックする年数
            
        Returns:
            (判定結果, 詳細メッセージ)
        """
        if df is None or df.empty or len(df) < years:
            return False, f"データ不足（{len(df) if df is not None else 0}年分）"
        
        # 最新のN年分を取得
        recent_data = df.tail(years)
        values = recent_data['value'].values
        
        # NaNをチェック
        if np.any(pd.isna(values)):
            return False, "欠損データあり"
        
        # 右肩上がりをチェック（単調増加）
        increasing_count = 0
        for i in range(1, len(values)):
            if values[i] > values[i-1]:
                increasing_count += 1
        
        # 少なくとも半数以上が増加していればOK
        threshold = (len(values) - 1) * 0.5
        is_increasing = increasing_count >= threshold
        
        if is_increasing:
            growth_rate = ((values[-1] - values[0]) / abs(values[0])) * 100 if values[0] != 0 else 0
            return True, f"右肩上がり（{growth_rate:.1f}%成長）"
        else:
            return False, "右肩上がりではない"
    
    def _score_revenue(self, df: pd.DataFrame) -> Tuple[float, Dict]:
        """経常収益（売上高）を評価"""
        is_increasing, message = self._check_increasing_trend(df, years=3)
        score = self.SCORING_WEIGHTS['revenue'] if is_increasing else 0
        
        return score, {
            'passed': is_increasing,
            'message': message,
            'max_score': self.SCORING_WEIGHTS['revenue'],
            'data': df
        }
    
    def _score_eps(self, df: pd.DataFrame) -> Tuple[float, Dict]:
        """EPSを評価"""
        is_increasing, message = self._check_increasing_trend(df, years=3)
        score = self.SCORING_WEIGHTS['eps'] if is_increasing else 0
        
        return score, {
            'passed': is_increasing,
            'message': message,
            'max_score': self.SCORING_WEIGHTS['eps'],
            'data': df
        }
    
    def _score_total_assets(self, df: pd.DataFrame) -> Tuple[float, Dict]:
        """総資産を評価"""
        is_increasing, message = self._check_increasing_trend(df, years=3)
        score = self.SCORING_WEIGHTS['total_assets'] if is_increasing else 0
        
        return score, {
            'passed': is_increasing,
            'message': message,
            'max_score': self.SCORING_WEIGHTS['total_assets'],
            'data': df
        }
    
    def _score_operating_cf(self, df: pd.DataFrame) -> Tuple[float, Dict]:
        """営業CFを評価"""
        if df is None or df.empty or len(df) < 3:
            return 0, {
                'passed': False,
                'message': 'データ不足',
                'max_score': self.SCORING_WEIGHTS['operating_cf'],
                'data': df
            }
        
        recent_data = df.tail(3)
        values = recent_data['value'].values
        
        # すべてプラスかつ増加傾向かチェック
        all_positive = np.all(values > 0)
        is_increasing, trend_msg = self._check_increasing_trend(df, years=3)
        
        passed = all_positive and is_increasing
        score = self.SCORING_WEIGHTS['operating_cf'] if passed else 0
        
        message = "常にプラス＆増加傾向" if passed else "プラス維持できず or 減少傾向"
        
        return score, {
            'passed': passed,
            'message': message,
            'max_score': self.SCORING_WEIGHTS['operating_cf'],
            'data': df
        }
    
    def _score_cash(self, df: pd.DataFrame) -> Tuple[float, Dict]:
        """現金等を評価"""
        is_increasing, message = self._check_increasing_trend(df, years=3)
        score = self.SCORING_WEIGHTS['cash'] if is_increasing else 0
        
        return score, {
            'passed': is_increasing,
            'message': message,
            'max_score': self.SCORING_WEIGHTS['cash'],
            'data': df
        }
    
    def _score_roe(self, df: pd.DataFrame) -> Tuple[float, Dict]:
        """ROEを評価"""
        if df is None or df.empty or len(df) < 3:
            return 0, {
                'passed': False,
                'message': 'データ不足',
                'max_score': self.SCORING_WEIGHTS['roe'],
                'data': df
            }
        
        recent_data = df.tail(3)
        values = recent_data['value'].values
        
        # すべて7%以上かチェック
        all_above_threshold = np.all(values >= self.ROE_THRESHOLD)
        score = self.SCORING_WEIGHTS['roe'] if all_above_threshold else 0
        
        avg_roe = np.mean(values)
        message = f"平均ROE {avg_roe:.1f}%" + (" (合格)" if all_above_threshold else " (基準未達)")
        
        return score, {
            'passed': all_above_threshold,
            'message': message,
            'max_score': self.SCORING_WEIGHTS['roe'],
            'data': df
        }
    
    def _score_equity_ratio(self, df: pd.DataFrame) -> Tuple[float, Dict]:
        """自己資本比率を評価"""
        if df is None or df.empty or len(df) < 3:
            return 0, {
                'passed': False,
                'message': 'データ不足',
                'max_score': self.SCORING_WEIGHTS['equity_ratio'],
                'data': df
            }
        
        recent_data = df.tail(3)
        values = recent_data['value'].values
        
        # すべて50%以上かチェック
        all_above_threshold = np.all(values >= self.EQUITY_RATIO_THRESHOLD)
        score = self.SCORING_WEIGHTS['equity_ratio'] if all_above_threshold else 0
        
        avg_ratio = np.mean(values)
        message = f"平均{avg_ratio:.1f}%" + (" (合格)" if all_above_threshold else " (基準未達)")
        
        return score, {
            'passed': all_above_threshold,
            'message': message,
            'max_score': self.SCORING_WEIGHTS['equity_ratio'],
            'data': df
        }
    
    def _score_dividend(self, df: pd.DataFrame) -> Tuple[float, Dict]:
        """配当を評価（非減配かつ右肩上がり）"""
        if df is None or df.empty or len(df) < 3:
            return 0, {
                'passed': False,
                'message': 'データ不足',
                'max_score': self.SCORING_WEIGHTS['dividend'],
                'data': df
            }
        
        recent_data = df.tail(3)
        values = recent_data['value'].values
        
        # 非減配チェック（前年以下にならない）
        non_decreasing = True
        for i in range(1, len(values)):
            if values[i] < values[i-1]:
                non_decreasing = False
                break
        
        # 右肩上がりチェック
        is_increasing = values[-1] > values[0]
        
        passed = non_decreasing and is_increasing
        score = self.SCORING_WEIGHTS['dividend'] if passed else 0
        
        message = "非減配＆右肩上がり" if passed else "減配あり or 横ばい"
        
        return score, {
            'passed': passed,
            'message': message,
            'max_score': self.SCORING_WEIGHTS['dividend'],
            'data': df
        }
    
    def _score_payout_ratio(self, df: pd.DataFrame) -> Tuple[float, Dict]:
        """配当性向を評価"""
        if df is None or df.empty or len(df) < 3:
            return 0, {
                'passed': False,
                'message': 'データ不足',
                'max_score': self.SCORING_WEIGHTS['payout_ratio'],
                'data': df
            }
        
        recent_data = df.tail(3)
        values = recent_data['value'].values
        
        # すべて40%以下かチェック
        all_below_threshold = np.all(values <= self.PAYOUT_RATIO_THRESHOLD)
        score = self.SCORING_WEIGHTS['payout_ratio'] if all_below_threshold else 0
        
        avg_ratio = np.mean(values)
        message = f"平均{avg_ratio:.1f}%" + (" (合格)" if all_below_threshold else " (基準超過)")
        
        return score, {
            'passed': all_below_threshold,
            'message': message,
            'max_score': self.SCORING_WEIGHTS['payout_ratio'],
            'data': df
        }


# テスト用
if __name__ == "__main__":
    # サンプルデータでテスト
    sample_data = {
        'stock_code': '7203',
        'company_name': 'トヨタ自動車',
        'revenue': pd.DataFrame({'year': ['2021', '2022', '2023'], 'value': [27000, 30000, 33000]}),
        'eps': pd.DataFrame({'year': ['2021', '2022', '2023'], 'value': [100, 120, 150]}),
        'total_assets': pd.DataFrame({'year': ['2021', '2022', '2023'], 'value': [50000, 52000, 55000]}),
        'operating_cf': pd.DataFrame({'year': ['2021', '2022', '2023'], 'value': [2000, 2500, 3000]}),
        'cash': pd.DataFrame({'year': ['2021', '2022', '2023'], 'value': [5000, 5500, 6000]}),
        'roe': pd.DataFrame({'year': ['2021', '2022', '2023'], 'value': [8.0, 9.0, 10.0]}),
        'equity_ratio': pd.DataFrame({'year': ['2021', '2022', '2023'], 'value': [55.0, 56.0, 57.0]}),
        'dividend': pd.DataFrame({'year': ['2021', '2022', '2023'], 'value': [50, 55, 60]}),
        'payout_ratio': pd.DataFrame({'year': ['2021', '2022', '2023'], 'value': [30.0, 32.0, 35.0]})
    }
    
    engine = ScoringEngine()
    result = engine.calculate_total_score(sample_data)
    
    print(f"総合スコア: {result['total_score']}/{result['max_score']}点")
    for key, score in result['scores'].items():
        detail = result['details'][key]
        status = "✓" if detail['passed'] else "✗"
        print(f"{status} {key}: {score}/{detail['max_score']}点 - {detail['message']}")
