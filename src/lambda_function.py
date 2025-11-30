import requests
from requests.auth import HTTPBasicAuth
import feedparser
import json
import os
import boto3
from datetime import datetime, timedelta

# 環境変数の取得
ACCESS_TOKEN = os.environ['ACCESS_TOKEN']
LINE_URL = os.environ['Lineurl']
RSS_URL = os.environ['rss_url']
USERNAME = os.environ['username']
PASSWORD = os.environ['password']

PARAM_NAME = "/rss/last_check/NSC_blog"
REGION = 'ap-northeast-1'  # 東京リージョン

# LINEメッセージ送信関数
#def send_broadcast_message(message):
#    headers = {
#        'Content-Type': 'application/json',
#        'Authorization': f'Bearer {ACCESS_TOKEN}'
#    }
#    data = {
#        'messages': [{'type': 'text', 'text': message}]
#    }
#    response = requests.post(LINE_URL, headers=headers, data=json.dumps(data))
#    print("LINE送信:", response.status_code, response.text)

# Discordメッセージ送信関数
def send_broadcast_message(message):
    webhook_url = os.environ['webhook_url']
    data = {
        "content": message
    }
    headers = {
        "Content-Type": "application/json"
    }
    response = requests.post(webhook_url, headers=headers, data=json.dumps(data))
    print("Discord送信:", response.status_code, response.text)

# RSS取得とパース
def fetch_rss_entries():
    response = requests.get(RSS_URL, auth=HTTPBasicAuth(USERNAME, PASSWORD))
    if response.status_code != 200:
        return None, response.status_code
    feed = feedparser.parse(response.content)
    return feed.entries, 200

# 通知メッセージ作成（日時表示をJSTに変更）
def create_notification(entry):
    title = entry.get('title', 'タイトル不明')
    link = entry.get('link', 'URL不明')
    published = entry.get('published_parsed')
    if published:
        # UTC時間をJSTに変換してフォーマット
        utc_dt = datetime(*published[:6])
        jst_dt = utc_dt + timedelta(hours=9)
        published_date = jst_dt.strftime("%Y-%m-%d %H:%M:%S JST")
    else:
        published_date = "日時不明"

    return (
        "全員にお知らせ：ブログが更新されました！\n"
        f"タイトル: {title}\n"
        f"URL: {link}\n"
        "------------------------------"
    )

# ISO8601日時文字列のパース（UTC想定）、JSTに変換して返す
def parse_iso8601_datetime(dt_str):
    try:
        utc_dt = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M:%S.%fZ")
    except ValueError:
        utc_dt = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M:%SZ")
    return utc_dt + timedelta(hours=9)  # JSTに変換

# SSMから前回チェック日時を取得
def get_last_check_timestamp():
    ssm = boto3.client('ssm', region_name=REGION)
    try:
        response = ssm.get_parameter(Name=PARAM_NAME)
        return response['Parameter']['Value']
    except ssm.exceptions.ParameterNotFound:
        return None

# SSMに現在日時（JST）を保存
def put_last_check_timestamp(timestamp):
    ssm = boto3.client('ssm', region_name=REGION)
    try:
        ssm.put_parameter(
            Name=PARAM_NAME,
            Value=timestamp,
            Overwrite=True
        )
        print(f"{PARAM_NAME} に保存しました: {timestamp}")
    except Exception as e:
        print("エラー:", e)

# Lambdaハンドラ
def lambda_handler(event, context):
    entries, status = fetch_rss_entries()

    if status != 200:
        message = f"RSS取得失敗: {status}"
        send_broadcast_message(message)
        return {'statusCode': status, 'body': message}

    if not entries:
        message = "RSSが空です"
        send_broadcast_message(message)
        return {'statusCode': 200, 'body': message}

    # 前回取得日時の取得（JSTで保存しているためJSTとして扱う）
    last_check_str = get_last_check_timestamp()
    if last_check_str:
        last_check_dt = datetime.strptime(last_check_str, "%Y-%m-%dT%H:%M:%SZ")  # JST文字列からdatetimeに変換
    else:
        # 初回はかなり昔の日時（JST）を設定
        last_check_dt = datetime(2000, 1, 1)

    new_entries = []
    for entry in entries:
        if 'published_parsed' not in entry:
            continue
        # entry.published_parsed はUTCなのでJSTに変換
        entry_dt_utc = datetime(*entry.published_parsed[:6])
        entry_dt = entry_dt_utc + timedelta(hours=9)  # JSTに変換
        if entry_dt > last_check_dt:
            new_entries.append(entry)

    if not new_entries:
        print("新しい記事はありません")
        return {'statusCode': 200, 'body': "新しい記事なし"}

    # 古い順に通知
    for entry in reversed(new_entries):
        message = create_notification(entry)
        send_broadcast_message(message)

    # 処理終了時に現在日本時間（JST）をSSMに保存
    now_jst = datetime.utcnow() + timedelta(hours=9)
    now_jst_str = now_jst.strftime("%Y-%m-%dT%H:%M:%SZ")
    put_last_check_timestamp(now_jst_str)

    return {'statusCode': 200, 'body': f"{len(new_entries)}件の新着記事を通知しました"}
