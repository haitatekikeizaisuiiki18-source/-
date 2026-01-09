"""
IRBANKスクレイピングモジュール
"""
import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import logging
from typing import Dict, Optional

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class IRBankScraper:
    """IRBANKから財務データをスクレイピングするクラス"""
    
    BASE_URL = "https://irbank.net"
    
    def __init__(self, delay: float = 2.0):
        """
        Args:
            delay: リクエスト間の待機時間（秒）
        """
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def get_company_data(self, stock_code: str) -> Optional[Dict]:
        """
        指定された銘柄コードの財務データを取得
        
        Args:
            stock_code: 銘柄コード（例：7203）
            
        Returns:
            財務データの辞書、取得失敗時はNone
        """
        try:
            url = f"{self.BASE_URL}/{stock_code}"
            logger.info(f"データ取得開始: {stock_code} - {url}")
            
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # 企業名を取得
            company_name = self._extract_company_name(soup)
            
            # 各種財務データを取得
            data = {
                'stock_code': stock_code,
                'company_name': company_name,
                'revenue': self._extract_revenue(soup),
                'eps': self._extract_eps(soup),
                'total_assets': self._extract_total_assets(soup),
                'operating_cf': self._extract_operating_cf(soup),
                'cash': self._extract_cash(soup),
                'roe': self._extract_roe(soup),
                'equity_ratio': self._extract_equity_ratio(soup),
                'dividend': self._extract_dividend(soup),
                'payout_ratio': self._extract_payout_ratio(soup)
            }
            
            logger.info(f"データ取得完了: {stock_code} - {company_name}")
            
            # 次のリクエストまで待機
            time.sleep(self.delay)
            
            return data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"ネットワークエラー: {stock_code} - {e}")
            return None
        except Exception as e:
            logger.error(f"データ取得エラー: {stock_code} - {e}")
            return None
    
    def _extract_company_name(self, soup: BeautifulSoup) -> str:
        """企業名を抽出"""
        try:
            # タイトルタグから企業名を取得
            title = soup.find('title')
            if title:
                name = title.text.split('|')[0].strip()
                return name
            
            # h1タグから取得
            h1 = soup.find('h1')
            if h1:
                return h1.text.strip()
            
            return "Unknown"
        except:
            return "Unknown"
    
    def _extract_revenue(self, soup: BeautifulSoup) -> pd.DataFrame:
        """経常収益データを抽出"""
        return self._extract_financial_data(soup, '売上高')
    
    def _extract_eps(self, soup: BeautifulSoup) -> pd.DataFrame:
        """EPSデータを抽出"""
        return self._extract_financial_data(soup, 'EPS')
    
    def _extract_total_assets(self, soup: BeautifulSoup) -> pd.DataFrame:
        """総資産データを抽出"""
        return self._extract_financial_data(soup, '総資産')
    
    def _extract_operating_cf(self, soup: BeautifulSoup) -> pd.DataFrame:
        """営業CFデータを抽出"""
        return self._extract_financial_data(soup, '営業CF')
    
    def _extract_cash(self, soup: BeautifulSoup) -> pd.DataFrame:
        """現金等データを抽出"""
        return self._extract_financial_data(soup, '現金等')
    
    def _extract_roe(self, soup: BeautifulSoup) -> pd.DataFrame:
        """ROEデータを抽出"""
        return self._extract_financial_data(soup, 'ROE')
    
    def _extract_equity_ratio(self, soup: BeautifulSoup) -> pd.DataFrame:
        """自己資本比率データを抽出"""
        return self._extract_financial_data(soup, '自己資本比率')
    
    def _extract_dividend(self, soup: BeautifulSoup) -> pd.DataFrame:
        """配当データを抽出"""
        return self._extract_financial_data(soup, '配当')
    
    def _extract_payout_ratio(self, soup: BeautifulSoup) -> pd.DataFrame:
        """配当性向データを抽出"""
        return self._extract_financial_data(soup, '配当性向')
    
    def _extract_financial_data(self, soup: BeautifulSoup, data_label: str) -> pd.DataFrame:
        """
        指定されたラベルの財務データをテーブルから抽出
        
        Args:
            soup: BeautifulSoupオブジェクト
            data_label: データのラベル（例：'売上高'）
            
        Returns:
            年度と値のDataFrame
        """
        try:
            # テーブルを探索
            tables = soup.find_all('table')
            
            for table in tables:
                # ヘッダーを確認
                th = table.find('th', string=lambda text: text and data_label in text)
                if th:
                    # 該当行を取得
                    row = th.find_parent('tr')
                    if row:
                        cells = row.find_all(['td', 'th'])
                        
                        # 年度ヘッダーを取得
                        header_row = table.find('tr')
                        headers = [cell.text.strip() for cell in header_row.find_all(['th', 'td'])]
                        
                        # データを取得
                        values = []
                        for cell in cells[1:]:  # 最初のセルはラベルなのでスキップ
                            try:
                                value_text = cell.text.strip().replace(',', '').replace('円', '').replace('%', '')
                                value = float(value_text) if value_text else None
                                values.append(value)
                            except:
                                values.append(None)
                        
                        # DataFrameを作成
                        if len(headers) > 1 and len(values) > 0:
                            df = pd.DataFrame({
                                'year': headers[1:len(values)+1],
                                'value': values
                            })
                            return df.dropna()
            
            # データが見つからない場合は空のDataFrame
            return pd.DataFrame(columns=['year', 'value'])
            
        except Exception as e:
            logger.error(f"データ抽出エラー ({data_label}): {e}")
            return pd.DataFrame(columns=['year', 'value'])
    
    def get_stock_info(self, stock_code: str) -> Optional[Dict]:
        """
        銘柄の基本情報を取得
        
        Args:
            stock_code: 銘柄コード
            
        Returns:
            基本情報の辞書
        """
        try:
            url = f"{self.BASE_URL}/{stock_code}"
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            info = {
                'stock_code': stock_code,
                'company_name': self._extract_company_name(soup),
                'url': url
            }
            
            time.sleep(self.delay)
            return info
            
        except Exception as e:
            logger.error(f"銘柄情報取得エラー: {stock_code} - {e}")
            return None


# テスト用
if __name__ == "__main__":
    scraper = IRBankScraper()
    
    # トヨタ自動車のデータを取得
    data = scraper.get_company_data("7203")
    
    if data:
        print(f"企業名: {data['company_name']}")
        print(f"売上高:\n{data['revenue']}")
        print(f"EPS:\n{data['eps']}")
