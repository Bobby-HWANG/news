import re
import warnings
import requests
from datetime import datetime
from urllib.parse import urlparse

warnings.filterwarnings('ignore', message='Unverified HTTPS request')


def clean_html(text):
    text = re.sub(r'<[^>]+>', '', text)
    text = (text
            .replace('&amp;', '&')
            .replace('&lt;', '<')
            .replace('&gt;', '>')
            .replace('&quot;', '"')
            .replace('&#039;', "'")
            .replace('&apos;', "'")
            .replace('&nbsp;', ' '))
    return text.strip()


def extract_media(original_link):
    if not original_link:
        return ''
    try:
        netloc = urlparse(original_link).netloc
        return netloc.replace('www.', '').split('.')[0]
    except Exception:
        return ''


def search_news(keyword, client_id, client_secret, display=30, sort='date'):
    url = 'https://openapi.naver.com/v1/search/news.json'
    headers = {
        'X-Naver-Client-Id': client_id,
        'X-Naver-Client-Secret': client_secret,
    }
    params = {
        'query': keyword,
        'display': min(display, 100),
        'start': 1,
        'sort': sort,
    }

    try:
        resp = requests.get(url, headers=headers, params=params, timeout=15, verify=False)
        resp.raise_for_status()
        data = resp.json()
    except requests.exceptions.HTTPError as e:
        raise Exception(f'네이버 API HTTP 오류 ({e.response.status_code}): {e.response.text}')
    except requests.exceptions.RequestException as e:
        raise Exception(f'네이버 API 요청 실패: {e}')

    articles = []
    seen = set()

    for item in data.get('items', []):
        link = item.get('link', '') or item.get('originallink', '')
        if link in seen:
            continue
        seen.add(link)

        pub_raw = item.get('pubDate', '')
        try:
            dt = datetime.strptime(pub_raw, '%a, %d %b %Y %H:%M:%S +0900')
            pub_date = dt.strftime('%Y-%m-%d %H:%M')
        except Exception:
            pub_date = pub_raw

        original_link = item.get('originallink', '')
        articles.append({
            'keyword': keyword,
            'title': clean_html(item.get('title', '')),
            'description': clean_html(item.get('description', '')),
            'link': item.get('link', ''),
            'originallink': original_link,
            'pub_date': pub_date,
            'media': extract_media(original_link),
        })

    return articles
