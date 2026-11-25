# TinyFishを日本語で試そう！

[TinyFish](https://docs.tinyfish.ai/) は AI エージェント向けの Web API だ。
**検索の Search とページ本文取得の Fetch はクレジット消費ゼロの無料**で、Agent / Browser は従量課金になる。
認証は全 API 共通で `X-API-Key` ヘッダーを使う。日本語クエリも日本語ページもそのまま扱える。

## セットアップ

```bash
cp .env.example .env
# .env の TINYFISH_API_KEY を、自分のキーに書き換える
# キーは https://agent.tinyfish.ai/api-keys で無料発行（クレジットカード不要）
```

## サンプル

### 1. `tinyfish_sample.py` — 素の API を直接叩く

外部依存はなく、標準ライブラリだけで動く。日本語クエリによる Search と、日本語ページから Markdown を抽出する Fetch を順に実行する。

```bash
python3 tinyfish_sample.py
```

### 2. `strands_tinyfish_agent.py` — Strands Agents + Amazon Bedrock

[Strands Agents](https://strandsagents.com/) のカスタムツールとして TinyFish 検索を渡し、Bedrock の Claude に回答させる対話型サンプルだ。

```bash
aws sso login --profile <プロファイル名>

uv run strands_tinyfish_agent.py
uv run strands_tinyfish_agent.py "KAGのみのるんって誰？"
```

## DuckDuckGo / Tavily との違い

- Tavily は LLM 向けの検索特化 API で、月 1,000 クレジットの無料枠がある。
- DuckDuckGo は検索エンジン本体だ。開発者向けの公式な汎用検索 API はない。
- TinyFish は検索、ページ本文取得、サイト操作（Agent）、ブラウザを 1 つの API キーで使える。Search / Fetch が無料なのが特徴だ。
