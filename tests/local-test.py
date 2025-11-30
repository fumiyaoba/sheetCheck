# tests/local-test.py

import os
import json
from unittest.mock import patch
from src.lambda_function import lambda_handler

# ===== 環境変数のセット =====
os.environ["ACCESS_TOKEN"] = "dummy_token"
os.environ["Lineurl"] = "https://example.com/line"
os.environ["rss_url"] = "https://example.com/rss.xml"
os.environ["username"] = "dummy_user"
os.environ["password"] = "dummy_pass"
os.environ["webhook_url"] = "https://example.com/webhook"

# ===== テスト用のRSSエントリのダミー =====
dummy_entries = [
    {
        "title": "テスト記事",
        "link": "https://example.com/article",
        "published_parsed": (2025, 2, 1, 12, 0, 0, 0, 0, 0)
    }
]


# ===== 実際の外部アクセスをモック =====
@patch("src.lambda_function.fetch_rss_entries")
@patch("src.lambda_function.get_last_check_timestamp")
@patch("src.lambda_function.put_last_check_timestamp")
@patch("src.lambda_function.send_broadcast_message")
def run_local_test(mock_send, mock_put, mock_get_last, mock_fetch):

    # RSS取得モック
    mock_fetch.return_value = (dummy_entries, 200)

    # 直近チェックは過去にする
    mock_get_last.return_value = "2023-01-01T00:00:00Z"

    event = {"test": "local_execution"}

    res = lambda_handler(event, None)

    print("====== RESULT ======")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    run_local_test()
