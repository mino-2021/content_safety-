# Content Safety API テスト

3つのコンテンツモデレーションAPIを比較テストするプロジェクト。

## セットアップ

```bash
uv sync
cp .env.example .env
```

`.env` に各APIの認証情報を設定:

| 変数 | 取得元 |
|---|---|
| `CONTENT_SAFETY_ENDPOINT` | Azure Portal → Content Safety リソース → キーとエンドポイント |
| `CONTENT_SAFETY_KEY` | 同上 |
| `OPENAI_API_KEY` | https://platform.openai.com/api-keys |
| `GOOGLE_CLOUD_API_KEY` | Google Cloud Console → APIとサービス → 認証情報 |

## 実行

```bash
# Azure AI Content Safety (テキスト + 画像)
uv run azure_moderation.py

# OpenAI Moderation API (テキスト)
uv run openai_moderation.py

# Google Cloud Natural Language API (テキスト)
uv run google_moderation.py
```

## API比較

| | Azure Content Safety | OpenAI Moderation | Google Natural Language |
|---|---|---|---|
| テキスト | o | o | o |
| 画像 | o | o | x |
| 重大度 | 0/2/4/6 の4段階 | 0〜1 のスコア + flagged判定 | 0〜1 の confidence |
| カテゴリ数 | 4 (Hate, SelfHarm, Sexual, Violence) | 11 (harassment, hate, self-harm, sexual, violence 等) | 16 (Toxic, Insult, Profanity, Derogatory 等) |
| 料金 | 有料 (Free枠あり) | 無料 | 有料 (Free枠あり) |

## インシデント通知パイプライン

Blob Storage へのアップロードを起点に、有害コンテンツを自動検出し Sentinel でインシデント管理する。

```
[Blob Storage] → [Azure Functions (Blob Trigger)]
                        ↓
              [Content Safety API で判定]
                        ↓
              [Log Analytics へログ送信 (Log Ingest API)]
                        ↓
              [Sentinel 分析ルールでインシデント検出 → 通知]
```

### 必要な Azure リソース

- Resource Group
- Storage Account + Blob Container (`uploads`)
- Content Safety（作成済み）
- Log Analytics ワークスペース + データ収集エンドポイント/ルール
- Microsoft Sentinel
- Azure Functions App (Python)

### Functions ローカル実行

```bash
func start
```
