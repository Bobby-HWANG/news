import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import json, base64
from datetime import datetime
from flask import Flask, request, Response, send_file
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

app = Flask(__name__)

WEB_DIR = os.path.join(os.path.dirname(__file__), '..', 'web')


@app.route('/', methods=['GET'])
def index():
    return send_file(os.path.join(WEB_DIR, 'index.html'))


@app.route('/api/analyze', methods=['POST'])
def analyze():
    body = request.get_json(force=True, silent=True) or {}
    keywords_raw = body.get('keywords', '').strip()
    count = int(body.get('count', 30))
    sort = body.get('sort', 'date')

    if not keywords_raw:
        return Response(
            f"data: {json.dumps({'error': '키워드를 입력해주세요.'})}\n\n",
            mimetype='text/event-stream'
        )

    keywords = [k.strip() for k in keywords_raw.split(',') if k.strip()]

    def stream():
        try:
            yield f"data: {json.dumps({'status': '🔑 API 키 확인 중...', 'pct': 5})}\n\n"

            cid = os.getenv('NAVER_CLIENT_ID', '').strip()
            csecret = os.getenv('NAVER_CLIENT_SECRET', '').strip()
            gkey = os.getenv('GEMINI_API_KEY', '').strip()
            if not all([cid, csecret, gkey]):
                yield f"data: {json.dumps({'error': '.env 파일에 NAVER_CLIENT_ID / NAVER_CLIENT_SECRET / GEMINI_API_KEY 가 필요합니다.'})}\n\n"
                return

            yield f"data: {json.dumps({'status': '📡 네이버 뉴스 수집 중...', 'pct': 15})}\n\n"

            from naver_api import search_news
            all_articles = []
            step_size = 30 // max(len(keywords), 1)
            for i, kw in enumerate(keywords):
                arts = search_news(kw, cid, csecret, display=count, sort=sort)
                all_articles.extend(arts)
                pct = 15 + (i + 1) * step_size
                yield f"data: {json.dumps({'status': f'📰 [{kw}] {len(arts)}건 수집 완료', 'pct': min(pct, 45)})}\n\n"

            yield f"data: {json.dumps({'status': f'✅ 총 {len(all_articles)}건 수집 완료', 'pct': 50})}\n\n"
            yield f"data: {json.dumps({'status': '🤖 Gemini AI 분석 중... (30초~1분 소요)', 'pct': 55})}\n\n"

            from gemini_api import analyze_news
            analysis = analyze_news(all_articles, keywords, gkey)

            yield f"data: {json.dumps({'status': '📊 HTML 대시보드 생성 중...', 'pct': 90})}\n\n"

            from dashboard import generate_html
            now = datetime.now()
            html = generate_html(all_articles, analysis, keywords, now)

            html_b64 = base64.b64encode(html.encode('utf-8')).decode('ascii')
            yield f"data: {json.dumps({'done': True, 'html': html_b64, 'pct': 100})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return Response(
        stream(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',
            'Connection': 'keep-alive',
        }
    )


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', 8080)), debug=False)
