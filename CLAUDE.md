# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Azure AI Content Safety API のテストプロジェクト。テキストおよび画像の有害コンテンツ検出（Hate, SelfHarm, Sexual, Violence）を行う。

## Commands

```bash
uv run main.py        # テキスト・画像分析を実行
uv add <package>      # 依存パッケージを追加
uv sync               # 依存関係を同期
```

## Configuration

- `.env` に `CONTENT_SAFETY_ENDPOINT` と `CONTENT_SAFETY_KEY` を設定（Azure Portal の Content Safety リソース「キーとエンドポイント」から取得）
- `.env` は `.gitignore` で除外済み

## Architecture

- `main.py` — `analyze_text(text)` と `analyze_image(filepath)` の2関数。`python-dotenv` で環境変数を読み込み、`azure-ai-contentsafety` SDK でAPIを呼び出す。
- 重大度は 0/2/4/6 の4段階（数値が高いほど有害）
