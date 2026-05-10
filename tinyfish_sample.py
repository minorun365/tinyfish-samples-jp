"""TinyFish API お試しサンプル（標準ライブラリのみ・依存ゼロ）

TinyFish は「AI エージェント向けの Web インフラ」をうたう統合 API。
- Search : Web 検索（構造化 JSON で返る）        … クレジット消費なし（無料）
- Fetch  : URL を実ブラウザでレンダリングして本文を Markdown / HTML / JSON 抽出 … 無料
- Agent  : 自然言語の指示で実サイトを操作・データ抽出 … クレジット消費（従量課金）
- Browser: リモートブラウザを Playwright/CDP で操作 … クレジット消費

このサンプルでは無料の Search / Fetch を中心に試す。Agent は最後にコメントアウトで例示。

実行:
    python3 tinyfish_sample.py
"""

import json
import os
import sys
import urllib.parse
import urllib.request

# --- API キーの読み込み（.env か環境変数から） -------------------------------

def load_api_key():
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


API_KEY = load_api_key()
HEADERS = {"X-API-Key": API_KEY, "Content-Type": "application/json"}


# --- 共通の HTTP ヘルパー -----------------------------------------------------

def http_get(url):
    req = urllib.request.Request(url, headers=HEADERS, method="GET")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def http_post(url, payload):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=HEADERS, method="POST")
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


# --- 1. Search API ------------------------------------------------------------

def demo_search():
    print("=" * 70)
    print("【1】Search API — 日本語クエリで Web 検索（無料）")
    print("=" * 70)

    params = urllib.parse.urlencode({
        "query": "Bedrock AgentCore とは",
        "location": "JP",   # 任意: 地域コード
        "language": "ja",   # 任意: 言語コード
    })
    result = http_get(f"https://api.search.tinyfish.ai?{params}")

    print(f"クエリ: {result.get('query')}")
    for r in result.get("results", [])[:5]:
        print(f"  [{r['position']}] {r['title']}")
        print(f"      {r['url']}")
        print(f"      {r.get('snippet', '')[:80]}...")
    print()


# --- 2. Fetch API -------------------------------------------------------------

def demo_fetch():
    print("=" * 70)
    print("【2】Fetch API — 日本語ページを実ブラウザでレンダリングして Markdown 抽出（無料）")
    print("=" * 70)

    result = http_post("https://api.fetch.tinyfish.ai", {
        "urls": ["https://aws.amazon.com/jp/bedrock/agentcore/"],
        "format": "markdown",   # markdown / html / json
        # "proxy_config": {"country_code": "JP"},  # 任意: 地域プロキシ
    })

    for page in result.get("results", []):
        print(f"URL      : {page['url']}")
        print(f"タイトル : {page.get('title')}")
        print(f"言語判定 : {page.get('language')}")
        text = page.get("text", "")
        print("--- 本文（先頭 500 文字）----------------------------------------")
        print(text[:500])
        print("...")
    for err in result.get("errors", []) or []:
        print(f"[失敗] {err}")
    print()


# --- 3. Agent API（クレジット消費するので既定では実行しない） -----------------

def demo_agent():
    """自然言語の goal でサイトを操作してデータ抽出する。
    ※クレジットを消費し、10 秒〜数分かかる。試すときだけ main から呼ぶ。"""
    print("=" * 70)
    print("【3】Agent API — 自然言語でサイトを操作（クレジット消費）")
    print("=" * 70)

    # 同期実行エンドポイント /run（完了まで待つ）。長時間タスクは /run-async や /run-sse を使う。
    result = http_post("https://agent.tinyfish.ai/v1/automation/run", {
        "url": "https://news.ycombinator.com/",
        # goal は英語で書くのが無難（cookbook のサンプルも全部英語）
        "goal": (
            "Extract the top 5 stories. For each, return title, url, points, "
            "and number of comments. Return the result as a JSON array."
        ),
        "browser_profile": "lite",  # lite（既定） / stealth（ボット対策が強いサイト向け）
    })
    print(json.dumps(result, ensure_ascii=False, indent=2)[:2000])
    print()


def main():
    print(f"使用中の API キー: {API_KEY[:18]}... （以降は伏字）\n")
    demo_search()
    demo_fetch()
    # demo_agent()  # ← クレジットを使ってよいときだけコメントを外す


if __name__ == "__main__":
    main()
