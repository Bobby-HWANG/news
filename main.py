import os
import sys
import json
import queue
import threading
import webbrowser
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
from dotenv import load_dotenv

PORT = 17291


# ── 경로 / 키 ─────────────────────────────────────────────────────────────────
def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def load_keys():
    env_path = os.path.join(get_base_dir(), '.env')
    if not os.path.exists(env_path):
        raise FileNotFoundError(f'.env 파일을 찾을 수 없습니다.\n경로: {env_path}')
    load_dotenv(env_path, override=True)
    cid     = os.getenv('NAVER_CLIENT_ID', '').strip()
    csecret = os.getenv('NAVER_CLIENT_SECRET', '').strip()
    gkey    = os.getenv('GEMINI_API_KEY', '').strip()
    if not all([cid, csecret, gkey]):
        raise ValueError('.env 에 NAVER_CLIENT_ID / NAVER_CLIENT_SECRET / GEMINI_API_KEY 가 모두 필요합니다.')
    return cid, csecret, gkey


# ── 서버 공유 상태 ─────────────────────────────────────────────────────────────
_state = {
    'running': False,
    'message': '',
    'done': False,
    'error': '',
    'html': '',
}


# ── 내장 HTTP 서버 ─────────────────────────────────────────────────────────────
class Handler(BaseHTTPRequestHandler):
    app = None  # App 인스턴스 참조

    # ── CORS preflight ──
    def do_OPTIONS(self):
        self._head(200)
        self.end_headers()

    # ── GET ──
    def do_GET(self):
        if self.path in ('/', '/dashboard'):
            html = _state['html'] or (
                '<html><meta charset="utf-8"><body style="font-family:맑은고딕;'
                'text-align:center;padding-top:120px">'
                '<h2>아직 생성된 대시보드가 없습니다</h2>'
                '<p>프로그램에서 키워드를 입력하고 분석을 먼저 실행해주세요.</p></body></html>'
            )
            data = html.encode('utf-8')
            self._head(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', len(data))
            self.end_headers()
            self.wfile.write(data)

        elif self.path == '/status':
            data = json.dumps({
                'running': _state['running'],
                'message': _state['message'],
                'done':    _state['done'],
                'error':   _state['error'],
            }).encode()
            self._head(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', len(data))
            self.end_headers()
            self.wfile.write(data)

        else:
            self.send_response(404)
            self.end_headers()

    # ── POST /analyze ──
    def do_POST(self):
        if self.path != '/analyze':
            self.send_response(404); self.end_headers(); return

        try:
            n    = int(self.headers.get('Content-Length', 0))
            body = json.loads(self.rfile.read(n))
            kws  = [k.strip() for k in body.get('keywords', '').split(',') if k.strip()]
            cnt  = int(body.get('count', 30))
            srt  = body.get('sort', 'date')

            if _state['running']:
                resp = json.dumps({'status': 'busy', 'message': '이미 분석 중'}).encode()
                self._head(409)
            elif not kws:
                resp = json.dumps({'status': 'error', 'message': '키워드 없음'}).encode()
                self._head(400)
            elif Handler.app:
                Handler.app.trigger_from_web(kws, cnt, srt)
                resp = json.dumps({'status': 'started'}).encode()
                self._head(200)
            else:
                resp = json.dumps({'status': 'error'}).encode()
                self._head(500)
        except Exception as e:
            resp = json.dumps({'status': 'error', 'message': str(e)}).encode()
            self._head(500)

        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', len(resp))
        self.end_headers()
        self.wfile.write(resp)

    def _head(self, code):
        self.send_response(code)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')

    def log_message(self, *a):
        pass  # 로그 억제


def start_server(app):
    Handler.app = app
    try:
        srv = HTTPServer(('localhost', PORT), Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
    except OSError:
        pass  # 포트 이미 사용 중 (중복 실행)


# ── 분석 파이프라인 ────────────────────────────────────────────────────────────
def run_pipeline(keywords, count, sort, log_q, done_cb):
    def log(msg, lvl='INFO'):
        log_q.put((msg, lvl))
        _state['message'] = msg

    _state.update(running=True, done=False, error='', message='시작...')

    try:
        log('API 키 로드 중...')
        cid, csecret, gkey = load_keys()
        log('API 키 로드 완료', 'SUCCESS')

        from naver_api import search_news
        all_articles = []
        for kw in keywords:
            log(f'[{kw}] 네이버 뉴스 수집 중... ({count}건 요청)', 'STEP')
            arts = search_news(kw, cid, csecret, display=count, sort=sort)
            all_articles.extend(arts)
            log(f'[{kw}] {len(arts)}건 수집 완료', 'SUCCESS')
        log(f'총 {len(all_articles)}건 수집 완료', 'SUCCESS')

        log('Gemini AI 분석 중... (30초~1분 소요)', 'STEP')
        from gemini_api import analyze_news
        analysis = analyze_news(all_articles, keywords, gkey)
        log('Gemini 분석 완료', 'SUCCESS')

        log('HTML 대시보드 생성 중...', 'STEP')
        from dashboard import generate_html
        now  = datetime.now()
        html = generate_html(all_articles, analysis, keywords, now)

        # 파일 저장
        fname = f'dashboard_{now.strftime("%Y%m%d_%H%M%S")}.html'
        fpath = os.path.join(get_base_dir(), fname)
        with open(fpath, 'w', encoding='utf-8') as f:
            f.write(html)

        # 서버에 최신 HTML 등록
        _state['html'] = html
        _state.update(running=False, done=True, message='완료')

        log(f'저장 완료 → {fpath}', 'SUCCESS')
        log('브라우저로 여는 중...', 'INFO')
        webbrowser.open(f'http://localhost:{PORT}/dashboard')
        log('완료! 브라우저에서 대시보드를 확인하세요.', 'SUCCESS')
        done_cb(True, fname)

    except Exception as e:
        _state.update(running=False, error=str(e), message=f'오류: {e}')
        log(f'오류: {e}', 'ERROR')
        done_cb(False, str(e))


# ── GUI ───────────────────────────────────────────────────────────────────────
class App(tk.Tk):
    BG   = '#f0f4f8'
    BLUE = '#1a73e8'

    def __init__(self):
        super().__init__()
        self.title('네이버 뉴스 수집 + Gemini 분석 대시보드')
        self.geometry('720x560')
        self.resizable(False, False)
        self.configure(bg=self.BG)

        self._log_q   = queue.Queue()
        self._running = False

        self._build()
        self._poll()

    # ── UI ──
    def _build(self):
        hdr = tk.Frame(self, bg=self.BLUE, pady=16)
        hdr.pack(fill='x')
        tk.Label(hdr, text='📰  네이버 뉴스 대시보드 생성기',
                 font=('맑은 고딕', 15, 'bold'), bg=self.BLUE, fg='white').pack()
        tk.Label(hdr, text='키워드 → 뉴스 수집 → Gemini 분석 → HTML 대시보드',
                 font=('맑은 고딕', 9), bg=self.BLUE, fg='#c8d9f8').pack()

        body = tk.Frame(self, bg=self.BG, padx=24, pady=18)
        body.pack(fill='both', expand=True)
        body.columnconfigure(1, weight=1)

        row = 0
        tk.Label(body, text='검색 키워드', font=('맑은 고딕', 10, 'bold'),
                 bg=self.BG).grid(row=row, column=0, sticky='w')
        tk.Label(body, text='여러 키워드: 콤마로 구분  예) 인공지능, 반도체, 전기차',
                 font=('맑은 고딕', 8), fg='#888', bg=self.BG
                 ).grid(row=row, column=1, sticky='w', padx=6)
        row += 1
        self._kw = tk.StringVar()
        tk.Entry(body, textvariable=self._kw, font=('맑은 고딕', 11),
                 relief='solid', bd=1
                 ).grid(row=row, column=0, columnspan=2, sticky='ew', pady=(4, 14))
        row += 1

        opt = tk.Frame(body, bg=self.BG)
        opt.grid(row=row, column=0, columnspan=2, sticky='w', pady=(0, 14))
        tk.Label(opt, text='기사 수 (키워드당):', font=('맑은 고딕', 10, 'bold'),
                 bg=self.BG).pack(side='left')
        self._count = tk.IntVar(value=30)
        ttk.Spinbox(opt, from_=10, to=100, increment=10, textvariable=self._count,
                    width=5, font=('맑은 고딕', 10)).pack(side='left', padx=8)
        tk.Label(opt, text='건', font=('맑은 고딕', 10), bg=self.BG
                 ).pack(side='left', padx=(0, 24))
        tk.Label(opt, text='정렬:', font=('맑은 고딕', 10, 'bold'),
                 bg=self.BG).pack(side='left')
        self._sort = tk.StringVar(value='date')
        ttk.Radiobutton(opt, text='최신순',   variable=self._sort, value='date').pack(side='left', padx=6)
        ttk.Radiobutton(opt, text='관련도순', variable=self._sort, value='sim').pack(side='left')
        row += 1

        self._btn = tk.Button(body, text='   분석 시작   ',
                               font=('맑은 고딕', 12, 'bold'),
                               bg=self.BLUE, fg='white', relief='flat',
                               padx=18, pady=8, cursor='hand2',
                               command=self._start)
        self._btn.grid(row=row, column=0, columnspan=2, pady=(0, 14))
        row += 1

        tk.Label(body, text='진행 상황', font=('맑은 고딕', 10, 'bold'),
                 bg=self.BG).grid(row=row, column=0, sticky='w')
        row += 1
        self._log_box = scrolledtext.ScrolledText(
            body, width=80, height=11,
            font=('Consolas', 9), state='disabled',
            bg='#1e1e1e', fg='#d4d4d4', relief='solid', bd=1)
        self._log_box.grid(row=row, column=0, columnspan=2, sticky='ew')

        for tag, color in {'INFO': '#d4d4d4', 'STEP': '#61dafb',
                           'SUCCESS': '#6fcf97', 'ERROR': '#eb5757'}.items():
            self._log_box.tag_configure(tag, foreground=color)

        self._status = tk.StringVar(value='준비')
        tk.Label(self, textvariable=self._status,
                 font=('맑은 고딕', 9), bg='#dde1e7', fg='#555',
                 anchor='w', padx=10, pady=4).pack(fill='x', side='bottom')

    def _poll(self):
        try:
            while True:
                msg, lvl = self._log_q.get_nowait()
                ts = datetime.now().strftime('%H:%M:%S')
                self._log_box.configure(state='normal')
                self._log_box.insert('end', f'[{ts}] {msg}\n', lvl)
                self._log_box.see('end')
                self._log_box.configure(state='disabled')
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def _start(self):
        if self._running:
            return
        raw = self._kw.get().strip()
        if not raw:
            messagebox.showwarning('입력 오류', '키워드를 입력해주세요.')
            return
        keywords = [k.strip() for k in raw.split(',') if k.strip()]
        self._launch(keywords, self._count.get(), self._sort.get())

    def _launch(self, keywords, count, sort):
        self._running = True
        self._btn.configure(state='disabled', text='분석 중...', bg='#999')
        self._status.set('분석 중...')
        threading.Thread(
            target=run_pipeline,
            args=(keywords, count, sort, self._log_q, self._on_done),
            daemon=True
        ).start()

    def _on_done(self, ok, msg):
        self._running = False
        self.after(0, lambda: self._status.set(f'완료 → {msg}' if ok else f'오류: {msg[:60]}'))
        self.after(0, lambda: self._btn.configure(
            state='normal', text='   분석 시작   ', bg=self.BLUE))

    # ── 대시보드에서 추가 검색 요청 처리 ──
    def trigger_from_web(self, keywords, count, sort):
        """HTTP 핸들러 스레드에서 호출 → tkinter 메인 스레드로 전달"""
        self.after(0, lambda: self._web_trigger(keywords, count, sort))

    def _web_trigger(self, keywords, count, sort):
        if self._running:
            return
        # GUI 필드 업데이트
        self._kw.set(', '.join(keywords))
        self._count.set(count)
        self._sort.set(sort)
        self._launch(keywords, count, sort)


if __name__ == '__main__':
    app = App()
    start_server(app)
    app.mainloop()
