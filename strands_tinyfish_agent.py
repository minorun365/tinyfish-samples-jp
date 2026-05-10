# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "strands-agents>=1.0",
#     "boto3",
#     "botocore[crt]",
# ]
# ///
"""Strands Agents から TinyFish の検索（＋本文取得）を使うサンプル

- LLM        : Amazon Bedrock の Claude（AWS プロファイル `sandbox`、us-east-1）
- ツール      : TinyFish Search API（無料・クレジット消費なし）/ Fetch API（無料）
- フレームワーク: Strands Agents（@tool デコレータでカスタムツールを定義）

実行（uv が依存を自動解決してくれる。Python 3.10+ も uv が用意）:
    uv run strands_tinyfish_agent.py
    uv run strands_tinyfish_agent.py "AgentCore の最新アップデートを調べて"

事前に AWS SSO ログインが必要:
    aws sso login --profile sandbox
"""

import json
import os
import sys
import urllib.parse
import urllib.request

import boto3
from strands import Agent, tool
from strands.models import BedrockModel

# --- 設定 --------------------------------------------------------------------

# すべて環境変数で上書き可能（デフォルトは作者の検証環境）
AWS_PROFILE = os.environ.get("AWS_PROFILE", "sandbox")
AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
# Bedrock の Claude モデル（us. クロスリージョン推論プロファイル）
MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "us.anthropic.claude-sonnet-4-6")


def load_tinyfish_api_key() -> str:
    key = os.environ.get("TINYFISH_API_KEY")
    if key:
        return key
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(env_path):
        with open(env_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith("#") or "=" not in line:
                    continue
                k, _, v = line.partition("=")
                if k.strip() == "TINYFISH_API_KEY":
                    return v.strip().strip('"').strip("'")
    sys.exit("TINYFISH_API_KEY が見つかりません（.env か環境変数に設定してください）")


TINYFISH_API_KEY = load_tinyfish_api_key()
TINYFISH_HEADERS = {"X-API-Key": TINYFISH_API_KEY, "Content-Type": "application/json"}


# --- TinyFish をカスタムツールとして定義（追加パッケージ不要、urllib のみ） ----

@tool
def tinyfish_search(query: str) -> str:
    """TinyFish の Search API で Web を検索し、最新情報を取得します。

    日本語のクエリにも対応しています。無料で、クレジットを消費しません。

    Args:
        query: 検索クエリ（日本語可）

    Returns:
        検索結果（タイトル・URL・スニペットの一覧テキスト）
    """
    params = urllib.parse.urlencode({"query": query, "location": "JP", "language": "ja"})
    req = urllib.request.Request(
        f"https://api.search.tinyfish.ai?{params}",
        headers=TINYFISH_HEADERS,
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    results = data.get("results", [])
    if not results:
        return "検索結果が見つかりませんでした。"
    parts = []
    for r in results[:6]:
        parts.append(f"[{r.get('position')}] {r.get('title')}\n{r.get('url')}\n{r.get('snippet', '')}")
    return "\n\n".join(parts)


@tool
def tinyfish_fetch(url: str) -> str:
    """TinyFish の Fetch API で URL を実ブラウザでレンダリングし、本文を Markdown で取得します。

    検索結果のページを深掘りして読みたいときに使います。無料で、クレジットを消費しません。

    Args:
        url: 取得したいページの URL

    Returns:
        ページのタイトルと本文（Markdown、長すぎる場合は先頭を抜粋）
    """
    payload = json.dumps({"urls": [url], "format": "markdown"}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.fetch.tinyfish.ai",
        data=payload,
        headers=TINYFISH_HEADERS,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    results = data.get("results", [])
    if not results:
        errs = data.get("errors") or []
        return f"取得に失敗しました: {errs}"
    page = results[0]
    text = page.get("text", "")
    if len(text) > 6000:
        text = text[:6000] + "\n...(以下省略)"
    return f"# {page.get('title')}\nURL: {page.get('url')} (language={page.get('language')})\n\n{text}"


# --- エージェント構築 --------------------------------------------------------

def build_agent() -> Agent:
    session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    model = BedrockModel(model_id=MODEL_ID, boto_session=session)
    return Agent(
        model=model,
        system_prompt=(
            "あなたは日本語で答えるリサーチアシスタントです。"
            "最新情報が必要なときは tinyfish_search で検索し、"
            "詳しく知りたいページがあれば tinyfish_fetch で本文を取得してください。"
            "回答には参照した URL を併記してください。"
        ),
        tools=[tinyfish_search, tinyfish_fetch],
    )


def ask(agent: Agent, prompt: str) -> None:
    """1 問投げて応答を表示し、使ったツール・トークンも出す。
    同期実行なので Strands 既定の PrintingCallbackHandler が
    応答テキストとツール使用状況を逐次ターミナルに流してくれる。"""
    result = agent(prompt)
    metrics = result.metrics
    used_tools = list(getattr(metrics, "tool_metrics", {}).keys())
    usage = getattr(metrics, "accumulated_usage", {})
    print(f"\n  ── 使用ツール: {used_tools or '（なし）'} / トークン(累計): {usage}")


def main() -> None:
    print(f"AWS profile: {AWS_PROFILE} / region: {AWS_REGION} / model: {MODEL_ID}")
    agent = build_agent()

    # 引数があればそれを 1 回だけ実行（バッチ用途）
    if len(sys.argv) > 1:
        prompt = " ".join(sys.argv[1:])
        print(f"プロンプト: {prompt}\n{'=' * 70}")
        ask(agent, prompt)
        return

    # 引数なし → 対話モード（同じ agent を使い回すので会話履歴も引き継がれる）
    print("=" * 70)
    print("対話モードです。質問を入力してください（終了: exit / quit / 空 Enter / Ctrl-D）")
    print("会話履歴はセッション中保持されます。履歴をクリアしたいときは :clear と入力。")
    print("=" * 70)
    while True:
        try:
            prompt = input("\n\033[1m>\033[0m ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nまた使ってね 🐟")
            break
        if not prompt or prompt.lower() in {"exit", "quit", ":q"}:
            print("また使ってね 🐟")
            break
        if prompt == ":clear":
            agent.clear_history()
            print("会話履歴をクリアしました。")
            continue
        try:
            ask(agent, prompt)
        except KeyboardInterrupt:
            print("\n（中断しました。次の質問をどうぞ）")
        except Exception as e:  # noqa: BLE001 - 落ちても対話を続けたい
            print(f"\n[エラー] {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
