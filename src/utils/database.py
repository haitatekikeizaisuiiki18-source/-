"""
データベース操作モジュール
"""
import sqlite3
import pandas as pd
from datetime import datetime
from typing import List, Dict, Optional
import json
import logging

logger = logging.getLogger(__name__)


class Database:
    """分析履歴とランキングを管理するデータベースクラス"""
    
    def __init__(self, db_path: str = "data/analysis_history.db"):
        """
        Args:
            db_path: データベースファイルのパス
        """
        self.db_path = db_path
        self._init_database()
    
    def _init_database(self):
        """データベースを初期化"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 分析履歴テーブル
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS analysis_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stock_code TEXT NOT NULL,
                company_name TEXT,
                total_score REAL,
                analysis_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                scores_json TEXT,
                details_json TEXT
            )
        ''')
        
        # 月間ランキングテーブル
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS monthly_ranking (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                year_month TEXT NOT NULL,
                stock_code TEXT NOT NULL,
                company_name TEXT,
                total_score REAL,
                rank INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(year_month, stock_code)
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info("データベース初期化完了")
    
    def save_analysis(self, score_result: Dict) -> int:
        """
        分析結果を保存
        
        Args:
            score_result: スコアリングエンジンの結果
            
        Returns:
            保存されたレコードのID
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO analysis_history 
                (stock_code, company_name, total_score, scores_json, details_json)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                score_result['stock_code'],
                score_result['company_name'],
                score_result['total_score'],
                json.dumps(score_result['scores']),
                json.dumps(score_result['details'], default=str)
            ))
            
            record_id = cursor.lastrowid
            conn.commit()
            logger.info(f"分析結果保存: {score_result['stock_code']} - ID: {record_id}")
            
            # 月間ランキングも更新
            self._update_monthly_ranking(
                score_result['stock_code'],
                score_result['company_name'],
                score_result['total_score']
            )
            
            return record_id
            
        except Exception as e:
            conn.rollback()
            logger.error(f"分析結果保存エラー: {e}")
            raise
        finally:
            conn.close()
    
    def get_analysis_history(self, stock_code: Optional[str] = None, limit: int = 100) -> pd.DataFrame:
        """
        分析履歴を取得
        
        Args:
            stock_code: 銘柄コード（指定時はその銘柄のみ）
            limit: 取得件数
            
        Returns:
            分析履歴のDataFrame
        """
        conn = sqlite3.connect(self.db_path)
        
        if stock_code:
            query = '''
                SELECT id, stock_code, company_name, total_score, analysis_date
                FROM analysis_history
                WHERE stock_code = ?
                ORDER BY analysis_date DESC
                LIMIT ?
            '''
            df = pd.read_sql_query(query, conn, params=(stock_code, limit))
        else:
            query = '''
                SELECT id, stock_code, company_name, total_score, analysis_date
                FROM analysis_history
                ORDER BY analysis_date DESC
                LIMIT ?
            '''
            df = pd.read_sql_query(query, conn, params=(limit,))
        
        conn.close()
        return df
    
    def get_latest_analysis(self, stock_code: str) -> Optional[Dict]:
        """
        指定銘柄の最新分析結果を取得
        
        Args:
            stock_code: 銘柄コード
            
        Returns:
            分析結果の辞書、存在しない場合はNone
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT stock_code, company_name, total_score, analysis_date, scores_json
            FROM analysis_history
            WHERE stock_code = ?
            ORDER BY analysis_date DESC
            LIMIT 1
        ''', (stock_code,))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return {
                'stock_code': result[0],
                'company_name': result[1],
                'total_score': result[2],
                'analysis_date': result[3],
                'scores': json.loads(result[4])
            }
        return None
    
    def _update_monthly_ranking(self, stock_code: str, company_name: str, total_score: float):
        """月間ランキングを更新"""
        year_month = datetime.now().strftime("%Y-%m")
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # 既存レコードを更新または新規挿入
            cursor.execute('''
                INSERT INTO monthly_ranking (year_month, stock_code, company_name, total_score, rank)
                VALUES (?, ?, ?, ?, 0)
                ON CONFLICT(year_month, stock_code) 
                DO UPDATE SET 
                    total_score = excluded.total_score,
                    company_name = excluded.company_name
            ''', (year_month, stock_code, company_name, total_score))
            
            # ランクを再計算
            cursor.execute('''
                WITH ranked AS (
                    SELECT 
                        id,
                        ROW_NUMBER() OVER (ORDER BY total_score DESC) as new_rank
                    FROM monthly_ranking
                    WHERE year_month = ?
                )
                UPDATE monthly_ranking
                SET rank = (SELECT new_rank FROM ranked WHERE ranked.id = monthly_ranking.id)
                WHERE year_month = ?
            ''', (year_month, year_month))
            
            conn.commit()
            logger.info(f"月間ランキング更新: {year_month} - {stock_code}")
            
        except Exception as e:
            conn.rollback()
            logger.error(f"月間ランキング更新エラー: {e}")
        finally:
            conn.close()
    
    def get_monthly_ranking(self, year_month: Optional[str] = None, limit: int = 50) -> pd.DataFrame:
        """
        月間ランキングを取得
        
        Args:
            year_month: 対象年月（YYYY-MM）、Noneの場合は今月
            limit: 取得件数
            
        Returns:
            ランキングのDataFrame
        """
        if year_month is None:
            year_month = datetime.now().strftime("%Y-%m")
        
        conn = sqlite3.connect(self.db_path)
        
        query = '''
            SELECT rank, stock_code, company_name, total_score, created_at
            FROM monthly_ranking
            WHERE year_month = ?
            ORDER BY rank ASC
            LIMIT ?
        '''
        
        df = pd.read_sql_query(query, conn, params=(year_month, limit))
        conn.close()
        
        return df
    
    def get_available_months(self) -> List[str]:
        """ランキングが存在する年月のリストを取得"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT DISTINCT year_month
            FROM monthly_ranking
            ORDER BY year_month DESC
        ''')
        
        months = [row[0] for row in cursor.fetchall()]
        conn.close()
        
        return months
    
    def compare_scores(self, stock_code: str) -> Optional[Dict]:
        """
        前回分析時とスコアを比較
        
        Args:
            stock_code: 銘柄コード
            
        Returns:
            比較結果の辞書
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT total_score, analysis_date, scores_json
            FROM analysis_history
            WHERE stock_code = ?
            ORDER BY analysis_date DESC
            LIMIT 2
        ''', (stock_code,))
        
        results = cursor.fetchall()
        conn.close()
        
        if len(results) < 2:
            return None
        
        current = {
            'total_score': results[0][0],
            'date': results[0][1],
            'scores': json.loads(results[0][2])
        }
        
        previous = {
            'total_score': results[1][0],
            'date': results[1][1],
            'scores': json.loads(results[1][2])
        }
        
        return {
            'current': current,
            'previous': previous,
            'score_diff': current['total_score'] - previous['total_score']
        }


# テスト用
if __name__ == "__main__":
    db = Database()
    
    # サンプルデータで保存テスト
    sample_result = {
        'stock_code': '7203',
        'company_name': 'トヨタ自動車',
        'total_score': 85.0,
        'scores': {'revenue': 15, 'eps': 15},
        'details': {}
    }
    
    record_id = db.save_analysis(sample_result)
    print(f"保存完了: ID {record_id}")
    
    # 履歴取得テスト
    history = db.get_analysis_history('7203')
    print(f"\n履歴:\n{history}")
    
    # ランキング取得テスト
    ranking = db.get_monthly_ranking()
    print(f"\n月間ランキング:\n{ranking}")
