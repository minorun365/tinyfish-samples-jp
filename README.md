# TinyFishを日本語で試そう！

[TinyFish](https://docs.tinyfish.ai/) は AI エージェント向けの Web API。
**Search（検索）と Fetch（ページ本文取得）はクレジット消費ゼロの無料**、Agent / Browser は従量課金。
認証は全 API 共通で `X-API-Key` ヘッダー。日本語クエリも日本語ページもそのまま扱える。

## セットアップ

```bash
cp .env.example .env
# .env の TINYFISH_API_KEY を、自分のキーに書き換える
# キーは https://agent.tinyfish.ai/api-keys で無料発行（クレジットカード不要）
```

## サンプル

### 1. `tinyfish_sample.py` — 素の API を直接叩く

依存なし（標準ライブラリのみ）。Search（日本語クエリ）→ Fetch（日本語ページの Markdown 抽出）を順に実行する。

```bash
python3 tinyfish_sample.py
```

### 2. `strands_tinyfish_agent.py` — Strands Agents + Amazon Bedrock

[Strands Agents](https://strandsagents.com/) のカスタムツールとして TinyFish 検索を渡し、Bedrock の Claude に回答させる対話型サンプル。

```bash
aws sso login --profile <プロファイル名>

uv run strands_tinyfish_agent.py
uv run strands_tinyfish_agent.py "KAGのみのるんって誰？"
```

## DuckDuckGo / Tavily との違い

- **Tavily** — LLM 向けの検索特化 API（無料枠は月 1,000 クレジット）。
- **DuckDuckGo** — 検索エンジン本体。開発者向けの公式な汎用検索 API は無い。
- **TinyFish** — 検索 + ページ本文取得 + サイト操作（Agent）+ ブラウザ を 1 つの API キーで。Search / Fetch が無料なのが特徴。
