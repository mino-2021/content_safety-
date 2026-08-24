# Content Safety インシデント通知パイプライン構築計画

## Context
現在、3つのContent Safety APIのテストスクリプトがローカルで動作している。
これを拡張し、Blob Storageにアップロードされたファイルを自動で有害判定し、
閾値を超えた場合にSentinelでインシデント通知する仕組みを構築する。

## アーキテクチャ

```
[Blob Storage] → [Azure Functions (Blob Trigger)]
                        ↓
              [Content Safety API で判定]
                        ↓
              [Log Analytics へログ送信 (Log Ingest API)]
                        ↓
              [Sentinel 分析ルールでインシデント検出 → 通知]
```

## 実装ステップ

### Phase 1: Azure リソース作成（Azure Portal で手動）

1. **リソースグループ** 作成（例: `rg-content-safety`）
2. **Storage Account + Blob Container** 作成
   - コンテナ名: `uploads`（画像・テキストファイルのアップロード先）
3. **Log Analytics ワークスペース** 作成
4. **データ収集エンドポイント (DCE)** 作成
5. **データ収集ルール (DCR)** + カスタムテーブル作成
   - テーブル名: `ContentSafetyLog_CL`
   - カラム: TimeGenerated, FileName, FileType, Hate, SelfHarm, Sexual, Violence, IsFlagged
6. **Microsoft Sentinel** を Log Analytics ワークスペースに有効化
7. **Azure Functions App** 作成（Python, Consumption プラン）

### Phase 2: Azure Functions コード実装

既存の `azure_moderation.py` の `analyze_text` / `analyze_image` を再利用。

新規ファイル:
- `function_app.py` — Blob Trigger の Azure Functions コード
  - Blob アップロードをトリガー
  - 拡張子で画像(.jpg/.png) / テキスト(.txt) を判別
  - Content Safety API で判定
  - 結果を Log Ingest API で Log Analytics に送信

追加パッケージ:
- `azure-functions`
- `azure-identity`
- `azure-monitor-ingestion`

### Phase 3: Sentinel 分析ルール設定（Azure Portal で手動）

- **分析ルール** 作成: `ContentSafetyLog_CL` から Hate > 0 or Violence > 0 等で検出
- **インシデント設定**: アラート発生時にインシデント自動作成
- （任意）メール通知のオートメーション設定

## 対象ファイル

| ファイル | 内容 |
|---|---|
| `function_app.py` | 新規: Azure Functions メインコード |
| `host.json` | 新規: Functions ホスト設定 |
| `requirements.txt` | 新規: Functions 用依存パッケージ（uv ではなく pip） |
| `.env.example` | 更新: 新しい環境変数を追加 |
| `README.md` | 更新: パイプライン構成の説明追加 |
| `CLAUDE.md` | 更新: 新ファイルの説明追加 |

## 検証方法

1. Azure Functions をローカルでテスト（`func start`）
2. Blob Storage にテスト画像・テキストをアップロード
3. Log Analytics でカスタムログにデータが入ることを確認
4. Sentinel でインシデントが自動生成されることを確認
