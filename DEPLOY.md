# Streamlit Cloud デプロイ設定

## デプロイ手順

1. **Streamlit Cloud にアクセス**
   - https://streamlit.io/cloud にアクセス
   - GitHubアカウントでサインイン

2. **新しいアプリをデプロイ**
   - "New app" をクリック
   - リポジトリ: `haitatekikeizaisuiiki18-source/-`
   - ブランチ: `main` または `genspark_ai_developer`
   - メインファイル: `app.py`

3. **デプロイ実行**
   - "Deploy!" をクリック
   - 自動的にアプリがビルド・デプロイされます

## 環境変数（オプション）

特に設定は不要ですが、以下を設定可能：

```
# リクエスト間隔の調整（秒）
SCRAPER_DELAY=2.0

# データベースパス
DB_PATH=data/analysis_history.db
```

## トラブルシューティング

### エラー: モジュールが見つからない
- `requirements.txt` が正しくコミットされているか確認
- Streamlit Cloudのログでインストール状況を確認

### データベースエラー
- `data/` ディレクトリが自動作成されます
- 初回起動時にSQLiteデータベースが自動生成されます

### スクレイピングエラー
- IRBANKのサイト構造が変更された可能性
- `src/scrapers/irbank_scraper.py` のセレクタを確認

## パフォーマンス最適化

1. **キャッシング**
   - Streamlitの `@st.cache_resource` を使用してコンポーネントをキャッシュ
   - 株価データは `@st.cache_data` でキャッシュ（TTL: 1時間推奨）

2. **リクエスト制限**
   - IRBANKへのリクエスト間隔: 2秒（デフォルト）
   - 連続分析時は適宜待機時間を調整

## セキュリティ

- ユーザー入力のバリデーションを実装済み
- XSS対策として Streamlit の安全なAPIを使用
- SQLインジェクション対策として parameterized queries を使用

## 機能拡張のアイデア

1. **通知機能**: スコアが閾値を超えたらメール通知
2. **API化**: REST APIエンドポイントの提供
3. **PDF出力**: 分析レポートのPDF出力
4. **複数銘柄比較**: 複数銘柄の同時比較機能
5. **AIコメント**: GPT-4による財務分析コメント生成

---

**最終更新**: 2026-01-09
