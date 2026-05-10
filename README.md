# TinyFishを日本語で試そう！

[TinyFish](https://docs.tinyfish.ai/) は「AI エージェントが Web を使うためのインフラ」をうたう統合 API。
4 つの API を **1 つの API キー**で使える点が売り。

| API | できること | 料金 |
|-----|-----------|------|
| **Search** | Web 検索。構造化 JSON（title / url / snippet / position）で返る | **無料**（クレジット消費なし、無料枠 5 req/min） |
| **Fetch** | URL を実ブラウザでレンダリングして本文を Markdown / HTML / JSON 抽出 | **無料**（25 req/min、1 リクエスト最大 10 URL） |
| **Agent** | 自然言語の `goal` で実サイトを操作・データ抽出（多段ワークフロー） | クレジット消費（従量課金）。10 秒〜数分 |
| **Browser** | リモートのステルス Chrome を Playwright/CDP で直接操作 | クレジット消費 |

認証は全 API 共通で `X-API-Key: <キー>` ヘッダー。キーは https://agent.tinyfish.ai/api-keys で発行（作成時に一度しか表示されないので即保存）。

## セットアップ

API キーを `.env` に置く（`.env` は `.gitignore` 済みなのでコミットされない）:

```bash
cp .env.example .env
# .env を開いて TINYFISH_API_KEY=sk-tinyfish-... を自分のキーに書き換える
```

環境変数 `TINYFISH_API_KEY` が設定済みならそちらが優先される（`.env` 不要）。

## ファイル

| ファイル | 内容 |
|---------|------|
| `tinyfish_sample.py` | 素の TinyFish API（Search / Fetch）を直接叩くサンプル。依存ゼロ（標準 `urllib` のみ） |
| `strands_tinyfish_agent.py` | **Strands Agents** から TinyFish 検索をツールにして、**Amazon Bedrock の Claude** に回答させる対話型サンプル |
| `.env.example` | API キーの記入テンプレート（`.env` にコピーして使う） |

## 1. 素の API を試す

```bash
python3 tinyfish_sample.py     # 標準ライブラリのみ・依存なし
```

Search（日本語クエリ）と Fetch（日本語ページの Markdown 抽出）を順に叩く。
`tinyfish_sample.py` の `main()` 内 `# demo_agent()` のコメントを外すと Agent API も試せる（**クレジット消費注意**）。

## 2. Strands Agents から検索させる

[Strands Agents](https://strandsagents.com/)（AWS のオープンソース AI エージェント SDK）から TinyFish の Search / Fetch を
`@tool` デコレータでカスタムツール化してエージェントに渡し、LLM（Amazon Bedrock の Claude）に回答させる対話型サンプル。

事前に Bedrock を使える AWS 認証が必要（例: SSO プロファイルでログイン）:

```bash
aws sso login --profile sandbox
```

実行:

```bash
# 対話モード（引数なし）: プロンプトに質問を打ち込んで会話を続けられる
uv run strands_tinyfish_agent.py
#   > Strands Agents って何？
#   > それはどこが作ってる？        ← 会話履歴を引き継ぐのでフォローアップOK
#   > :clear                        ← 履歴クリア
#   > exit                          ← 終了（quit / 空 Enter / Ctrl-D でも可）

# バッチモード（引数あり）: 1問だけ実行して終了
uv run strands_tinyfish_agent.py "AgentCore の最新アップデートを調べて"
```

AWS の設定は環境変数で上書きできる（デフォルトは作者の検証環境 `sandbox` / `us-east-1` / `us.anthropic.claude-sonnet-4-6`）:

```bash
AWS_PROFILE=myprofile AWS_REGION=ap-northeast-1 BEDROCK_MODEL_ID=jp.anthropic.claude-sonnet-4-6 \
  uv run strands_tinyfish_agent.py
```

`uv run` が Python 3.10+ と依存を自動セットアップする。

> 注: システムの `python3` が 3.9 で Strands（3.10+ 必須）を動かせないため `uv run` を使う。
> `strands_tinyfish_agent.py` の先頭に PEP 723 のインラインメタデータ（`requires-python` / `dependencies`）が書いてあるので、`uv run` だけで隔離環境が自動構築される。
> Bedrock 呼び出しは `BedrockModel(boto_session=boto3.Session(profile_name="sandbox", ...))` でプロファイルを指定している。

## DuckDuckGo / Tavily との違い

| 観点 | TinyFish | Tavily | DuckDuckGo |
|------|----------|--------|------------|
| 立ち位置 | Web 検索 + 本文取得 + エージェント操作 + ブラウザの**統合プラットフォーム** | AI/RAG エージェント向けの**検索特化** API（検索 + 軽い本文抽出） | 一般向け**検索エンジン**（公式の汎用検索 API は無い／非推奨ラッパー頼み） |
| 認証 | `X-API-Key` ヘッダー | リクエストボディに `api_key`（または `Authorization: Bearer`） | — |
| 検索結果 | 実ブラウザレンダリングの構造化 JSON。「キャッシュしない／常に最新」を強調 | LLM 向けに整形済み（`answer` 要約付きオプションあり） | HTML スクレイピング相当 |
| 本文取得（Fetch 相当） | あり（実ブラウザで SPA も可、Markdown 化） | `extract` あり（簡易）。本格的にやるなら Firecrawl 等を別途併用が定番 | なし |
| エージェント操作 | あり（`goal` で多段操作・データ抽出） | なし | なし |
| 無料枠 | Search / Fetch が**完全無料・無制限クレジット**（レート上限のみ） | 月 1,000 クレジット | API としては実質提供なし |
| 日本語 | クエリ・ページとも OK（後述） | クエリ OK | — |

ざっくり言うと:
- **Tavily** = 「LLM に食わせる検索結果がほしい」に最適化された検索 API。シンプル。LangChain/LlamaIndex 連携が手厚い。
- **DuckDuckGo** = そもそも開発者向けの正式な汎用検索 API が無い（プライバシー重視の検索エンジン本体）。エージェントから安定して使うのは難しい。
- **TinyFish** = Tavily 的な検索 + ページ本文取得 + 「サイトをポチポチ操作してデータを取る」エージェント機能まで 1 セット。Search/Fetch がタダなのでプロトタイプのコストがゼロ。その代わり Agent/Browser は従量課金。

> 補足: Tavily は 2026 年 2 月に Nebius に買収された。価格・ロードマップの安定性を気にするチームが TinyFish への乗り換えを検討、という比較記事も出ている（あくまで外部記事の論調）。

## 日本語対応

ドキュメントに「多言語対応」と明記はされていないが、実際に叩いた結果は良好:

- **Search**: `query` に日本語をそのまま渡せる。`location=JP` / `language=ja` パラメータで日本向けにローカライズ可能。実際「Bedrock AgentCore とは」で Qiita・AWS 日本語ページ・国内ブログがちゃんと上位に来た。
- **Fetch**: 日本語ページ（`aws.amazon.com/jp/...`）を Markdown 化でき、レスポンスの `language` も `"ja"` と正しく判定された。本文も文字化けなし。
- **Agent**: `goal`（指示文）は英語で書くのが無難（公式 cookbook のサンプルは全部英語）。日本語サイトの操作自体は可能。

→ **検索・本文取得の用途なら日本語で普通に使える**。エージェント操作の指示だけ英語で書くのがおすすめ。
