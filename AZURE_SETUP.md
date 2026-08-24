# Azure リソース構築手順

Content Safety インシデント通知パイプラインに必要な Azure リソースの構築手順。

## リソース一覧

| リソース | 名前 | リージョン | リソースグループ |
|---|---|---|---|
| Content Safety | content-safety-mino-2024 | East US | RAGtest |
| Storage Account | contentsafetymino2024 | Japan East | RAGtest |
| Blob Container | uploads | - | - |
| Log Analytics ワークスペース | law-content-safety-mino2024 | Japan East | RAGtest |
| データ収集エンドポイント (DCE) | dce-content-safety-mino2024 | Japan East | RAGtest |
| データ収集ルール (DCR) | dcr-content-safety | Japan East | RAGtest |
| カスタムテーブル | ContentSafetyLog_CL | - | - |
| Microsoft Sentinel | (law-content-safety-mino2024 に有効化) | Japan East | RAGtest |
| Azure Functions App | func-content-safety-mino2024 | Japan East | RAGtest |

## 構築手順

### 1. リソースグループ

既存の `RAGtest` を使用。

### 2. Storage Account + Blob Container

1. Azure Portal → ストレージ アカウント → 作成
2. 設定:
   - リソースグループ: `RAGtest`
   - プライマリサービス: Blob Storage
   - リージョン: Japan East
   - パフォーマンス: Standard
   - 冗長性: LRS
3. 作成後、左メニュー「データ ストレージ」→「コンテナー」→「+ コンテナー」
   - 名前: `uploads`

### 3. Log Analytics ワークスペース

1. Azure Portal → Log Analytics ワークスペース → 作成
2. 設定:
   - リソースグループ: `RAGtest`
   - 名前: `law-content-safety-mino2024`
   - リージョン: Japan East

### 4. データ収集エンドポイント (DCE)

1. Azure Portal → データ収集エンドポイント → 作成
2. 設定:
   - 名前: `dce-content-safety-mino2024`
   - リソースグループ: `RAGtest`
   - リージョン: Japan East

※ `microsoft.insights` リソースプロバイダーが未登録の場合:
サブスクリプション → リソース プロバイダー → `microsoft.insights` を検索 → 登録

※ DCE と Log Analytics ワークスペースのリージョンは必ず一致させること。

### 5. データ収集ルール (DCR) + カスタムテーブル

1. Log Analytics ワークスペース → テーブル → 作成 → 新しいカスタム ログ (DCR ベース)
2. 設定:
   - テーブル名: `ContentSafetyLog`（自動で `_CL` が付く）
   - データ収集ルール: 新規作成 → 名前: `dcr-content-safety`
   - データ収集エンドポイント: `dce-content-safety-mino2024`
3. スキーマ設定で `sample_log.json` をアップロード
   - カラム: TimeGenerated, FileName, FileType, Hate, SelfHarm, Sexual, Violence, IsFlagged

### 6. Microsoft Sentinel

1. Azure Portal → Microsoft Sentinel → 作成
2. ワークスペース `law-content-safety-mino2024` を選択 → 追加

### 7. Azure Functions App

1. Azure Portal → 関数アプリ → 作成
2. ホスティングプラン: フレックス従量課金
3. 設定:
   - リソースグループ: `RAGtest`
   - 関数アプリ名: `func-content-safety-mino2024`
   - ランタイム スタック: Python 3.11
   - リージョン: Japan East
   - ストレージ アカウント: `contentsafetymino2024`
   - インスタンスサイズ: 512 MB
   - ゾーン冗長: 無効

### 8. Functions App 環境変数設定

Azure Portal → `func-content-safety-mino2024` → 設定 → 環境変数 で以下を追加:

| 名前 | 値 |
|---|---|
| `CONTENT_SAFETY_ENDPOINT` | `https://content-safety-mino-2024.cognitiveservices.azure.com/` |
| `CONTENT_SAFETY_KEY` | Content Safety の API キー |
| `DCE_ENDPOINT` | `https://dce-content-safety-mino2024-58s0.japaneast-1.ingest.monitor.azure.com` |
| `DCR_RULE_ID` | `dcr-367501366e8d4bed820266f74239e55a` |
| `DCR_STREAM_NAME` | `Custom-ContentSafetyLog_CL` |

### 9. ストレージ アカウントの権限設定

`contentsafetymino2024` → アクセス制御 (IAM) → ロールの割り当ての追加:
- ロール: ストレージ BLOB データ共同作成者
- メンバー: 自分のアカウント

### 10. ツールのインストール

```bash
# Azure Functions Core Tools
npm install -g azure-functions-core-tools@4 --unsafe-perm true

# Azure CLI
winget install Microsoft.AzureCLI
```

### 11. Azure CLI ログイン + デプロイ

```bash
az login --tenant 498d51d0-3336-4289-950b-340fd3fe148c
func azure functionapp publish func-content-safety-mino2024 --python
```

### 12. ストレージ接続先の修正

Functions App 作成時に自動選択されたストレージが `contentsafetymino2024` と異なる場合、接続先を変更:

```bash
az storage account show-connection-string --name contentsafetymino2024 --resource-group RAGtest -o tsv
az functionapp config appsettings set --name func-content-safety-mino2024 --resource-group RAGtest --settings "AzureWebJobsStorage=<上のコマンドで取得した接続文字列>"
```

### 13. Event Grid イベントサブスクリプション設定

フレックス従量課金プランでは Blob Trigger に Event Grid ソースが必要。

1. `Microsoft.EventGrid` リソースプロバイダーを登録:
```bash
az provider register --namespace Microsoft.EventGrid
```

2. Functions App のシステムキーを取得:
```bash
az functionapp keys list --name func-content-safety-mino2024 --resource-group RAGtest --query "systemKeys.blobs_extension" -o tsv
```

3. Azure Portal → `contentsafetymino2024` → イベント → + イベント サブスクリプション
   - 名前: `content-safety-blob-trigger`
   - イベントの種類: 「BLOB の作成」のみチェック
   - エンドポイントのタイプ: Web Hook
   - エンドポイント:
   ```
   https://func-content-safety-mino2024-g5cub4gxg4djf4b9.japaneast-01.azurewebsites.net/runtime/webhooks/blobs?functionName=Host.Functions.content_safety_trigger&code=<取得したシステムキー>
   ```
   - イベントスキーマ: Event Grid スキーマ
   - システム トピック名: 任意（例: `contentsafetymino2024-topic`）

### 14. Functions App マネージド ID + DCR 権限設定

Functions App から Log Analytics にログを送信するための権限設定。

1. マネージド ID を有効化:
```bash
az functionapp identity assign --name func-content-safety-mino2024 --resource-group RAGtest
```

2. DCR への書き込み権限を付与:
   - Azure Portal → `dcr-content-safety` → アクセス制御 (IAM) → ロールの割り当ての追加
   - ロール: 監視メトリック発行者
   - アクセスの割り当て先: マネージド ID
   - メンバー: `func-content-safety-mino2024`（関数アプリ）

### 15. 動作テスト

```bash
# 画像アップロード
az storage blob upload --account-name contentsafetymino2024 --container-name uploads --file sample.jpg --name test_image.jpg --auth-mode key --overwrite

# 有害テキストアップロード
echo "You are an idiot." > test.txt
az storage blob upload --account-name contentsafetymino2024 --container-name uploads --file test.txt --name test_hate.txt --auth-mode key --overwrite
```

確認方法:
- Azure Portal → `func-content-safety-mino2024` → 関数 → `content_safety_trigger` → 呼び出し で実行履歴を確認
- Azure Portal → `func-content-safety-mino2024` → 関数 → `content_safety_trigger` → ログ でリアルタイムログを確認
- Azure Portal → `law-content-safety-mino2024` → ログ → クエリ `ContentSafetyLog_CL` でログデータを確認

### 16. アラートルール設定

有害コンテンツ検出時にアラートを発火する。

1. Azure Portal → `law-content-safety-mino2024` → 監視 → 警告 → + 作成 → アラート ルール
2. 条件:
   - カスタム ログ検索
   - クエリ:
   ```
   ContentSafetyLog_CL
   | where Hate > 0 or Violence > 0 or SelfHarm > 0 or Sexual > 0
   ```
   - しきい値: 結果の件数が 0 より大きい
   - 評価の頻度: 5分
   - 期間: 5分
3. アラート ルール名: `content-safety-alert`
4. 作成

### 17. メール通知設定

アラート発火時にメールで通知する。

1. `content-safety-alert` → 編集 → アクション タブ
2. 「アクション グループの作成」をクリック
3. 基本タブ:
   - 名前: `content-safety-notify`
   - リージョン: Global
4. 通知タブ:
   - 通知の種類: 「メール/SMS メッセージ/プッシュ/音声」
   - メール にチェック → 通知先メールアドレスを入力
5. 保存

※ メール差出人は `azure-noreply@microsoft.com`。迷惑メールフォルダも確認すること。
