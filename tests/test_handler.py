# tests/test_handler.py

import json
from unittest.mock import patch
from src.lambda_function import lambda_handler


# モックRSSエントリ
dummy_entries = [
    {
        "title": "pytest記事",
        "link": "https://example.com/test",
        "published_parsed": (2025, 2, 1, 12, 0, 0, 0, 0, 0)
    }
]


@patch("src.lambda_function.fetch_rss_entries")
@patch("src.lambda_function.get_last_check_timestamp")
@patch("src.lambda_function.put_last_check_timestamp")
@patch("src.lambda_function.send_broadcast_message")
def test_lambda_handler(mock_send, mock_put, mock_get_last, mock_fetch):

    mock_fetch.return_value = (dummy_entries, 200)
    mock_get_last.return_value = "2023-01-01T00:00:00Z"

    event = {"test": "pytest"}

    result = lambda_handler(event, None)

    assert isinstance(result, dict)
    assert result["statusCode"] == 200
    assert "通知" in result["body"] or "新着記事" in result["body"]
