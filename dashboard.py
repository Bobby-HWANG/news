import json
from collections import Counter


def generate_html(articles, analysis, keywords, timestamp):
    # --- 통계 계산 (Python에서 직접) ---
    keyword_counts = Counter(a['keyword'] for a in articles)
    media_counter = Counter(a['media'] for a in articles if a['media'])
    top_media = media_counter.most_common(10)

    # keyword_analysis에 실제 기사 수 보정
    ka = analysis.get('keyword_analysis', [])
    for item in ka:
        kw = item.get('keyword', '')
        item['article_count'] = keyword_counts.get(kw, 0)

    sentiment = analysis.get('sentiment', {'positive': 33, 'neutral': 34, 'negative': 33, 'reason': ''})
    total = sentiment.get('positive', 0) + sentiment.get('neutral', 0) + sentiment.get('negative', 0)
    if total == 0:
        total = 100

    app_data = {
        'keywords': keywords,
        'generated_at': timestamp.strftime('%Y년 %m월 %d일 %H:%M'),
        'total_articles': len(articles),
        'analysis': analysis,
        'articles': [
            {k: v for k, v in a.items()} for a in articles
        ],
        'stats': {
            'keyword_labels': list(keyword_counts.keys()),
            'keyword_counts': list(keyword_counts.values()),
            'media_labels': [m[0] for m in top_media],
            'media_counts': [m[1] for m in top_media],
            'sentiment_pos': sentiment.get('positive', 0),
            'sentiment_neu': sentiment.get('neutral', 0),
            'sentiment_neg': sentiment.get('negative', 0),
        }
    }

    data_json = json.dumps(app_data, ensure_ascii=False)
    template = _get_template()
    return template.replace('/*__APP_DATA__*/', data_json)


def _get_template():
    return r"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>뉴스 대시보드</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<style>
  :root {
    --primary: #1a73e8;
    --primary-dark: #1557b0;
    --success: #2ecc71;
    --warning: #f39c12;
    --danger: #e74c3c;
    --bg: #f0f4f8;
    --card-bg: #ffffff;
    --text: #2d3748;
    --muted: #718096;
    --border: #e2e8f0;
  }
  * { box-sizing: border-box; }
  body { background: var(--bg); color: var(--text); font-family: 'Segoe UI', '맑은 고딕', sans-serif; }

  .hero {
    background: linear-gradient(135deg, var(--primary) 0%, #0d47a1 100%);
    color: white; padding: 40px 0 30px;
  }
  .hero h1 { font-size: 1.8rem; font-weight: 700; margin: 0; }
  .hero .meta { opacity: 0.85; font-size: 0.9rem; margin-top: 8px; }
  .badge-kw {
    background: rgba(255,255,255,0.2); border-radius: 20px;
    padding: 4px 14px; margin: 3px; display: inline-block; font-size: 0.85rem;
  }

  .section-title {
    font-size: 1.1rem; font-weight: 700; color: var(--primary);
    border-left: 4px solid var(--primary); padding-left: 12px;
    margin-bottom: 18px;
  }
  .card {
    border: none; border-radius: 12px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.07);
    background: var(--card-bg);
  }
  .card-body { padding: 20px; }

  .summary-box {
    background: linear-gradient(135deg, #e8f0fe 0%, #f0f4f8 100%);
    border-left: 4px solid var(--primary);
    border-radius: 8px; padding: 18px 20px;
    font-size: 0.95rem; line-height: 1.8; color: #2d3748;
  }
  .insight-box {
    background: #fffbeb; border-left: 4px solid var(--warning);
    border-radius: 8px; padding: 18px 20px;
    font-size: 0.95rem; line-height: 1.8; color: #2d3748;
  }

  .trend-card {
    border-radius: 10px; padding: 16px 18px;
    background: white; border: 1px solid var(--border);
    transition: box-shadow 0.2s;
  }
  .trend-card:hover { box-shadow: 0 4px 16px rgba(26,115,232,0.12); }
  .trend-num {
    width: 28px; height: 28px; border-radius: 50%;
    background: var(--primary); color: white;
    font-size: 0.8rem; font-weight: 700;
    display: inline-flex; align-items: center; justify-content: center;
    margin-right: 10px; flex-shrink: 0;
  }
  .trend-title { font-weight: 700; font-size: 0.95rem; color: var(--text); }
  .trend-desc { font-size: 0.87rem; color: var(--muted); margin-top: 6px; line-height: 1.6; }

  .point-item {
    padding: 10px 14px; margin-bottom: 8px;
    background: #f8faff; border-radius: 8px;
    border-left: 3px solid var(--primary);
    font-size: 0.9rem; line-height: 1.6;
  }

  .kw-issue-card {
    border-radius: 10px; padding: 16px 18px;
    background: white; border: 1px solid var(--border);
    margin-bottom: 12px;
  }
  .kw-badge {
    display: inline-block; background: var(--primary);
    color: white; padding: 3px 12px; border-radius: 20px;
    font-size: 0.8rem; font-weight: 600; margin-bottom: 8px;
  }
  .kw-count { font-size: 0.8rem; color: var(--muted); margin-left: 8px; }
  .kw-issue { font-size: 0.9rem; color: var(--text); line-height: 1.7; }

  .article-card {
    border-radius: 10px; background: white;
    border: 1px solid var(--border); margin-bottom: 10px;
    padding: 14px 16px; transition: box-shadow 0.2s;
  }
  .article-card:hover { box-shadow: 0 3px 12px rgba(0,0,0,0.1); }
  .article-kw {
    font-size: 0.75rem; font-weight: 600;
    padding: 2px 10px; border-radius: 12px;
    background: #e8f0fe; color: var(--primary);
    display: inline-block; margin-bottom: 6px;
  }
  .article-title {
    font-size: 0.95rem; font-weight: 600;
    color: var(--text); text-decoration: none; line-height: 1.5;
  }
  .article-title:hover { color: var(--primary); text-decoration: underline; }
  .article-desc { font-size: 0.85rem; color: var(--muted); margin-top: 4px; line-height: 1.6; }
  .article-meta { font-size: 0.78rem; color: #a0aec0; margin-top: 6px; }
  .media-tag {
    display: inline-block; background: #f7fafc;
    border: 1px solid var(--border); border-radius: 4px;
    padding: 1px 8px; font-size: 0.75rem; color: var(--muted);
    margin-right: 6px;
  }

  .filter-bar { margin-bottom: 16px; display: flex; gap: 8px; flex-wrap: wrap; }
  .filter-btn {
    padding: 5px 14px; border-radius: 20px; border: 1px solid var(--border);
    background: white; color: var(--muted); font-size: 0.85rem; cursor: pointer;
    transition: all 0.15s;
  }
  .filter-btn.active, .filter-btn:hover {
    background: var(--primary); color: white; border-color: var(--primary);
  }

  #search-input {
    border-radius: 8px; border: 1px solid var(--border);
    padding: 8px 14px; font-size: 0.9rem; width: 100%; max-width: 360px;
  }
  #search-input:focus { outline: none; border-color: var(--primary); }

  .sentiment-bar {
    height: 10px; border-radius: 5px; overflow: hidden;
    display: flex; margin: 8px 0;
  }
  .sentiment-bar .pos { background: var(--success); }
  .sentiment-bar .neu { background: #95a5a6; }
  .sentiment-bar .neg { background: var(--danger); }

  .chart-container { position: relative; }
  footer { background: #2d3748; color: #a0aec0; font-size: 0.8rem; padding: 20px 0; margin-top: 40px; text-align: center; }

  /* 클릭 가능한 카드 공통 */
  .clickable-card { cursor: pointer; transition: box-shadow 0.18s, transform 0.18s; }
  .clickable-card:hover { box-shadow: 0 6px 20px rgba(26,115,232,0.18) !important; transform: translateY(-2px); }
  .link-hint { font-size: 0.8rem; margin-left: 6px; opacity: 0; transition: opacity 0.15s; flex-shrink: 0; }
  .clickable-card:hover .link-hint { opacity: 1; }
  .point-item { display: flex; justify-content: space-between; align-items: center; }

  /* 모달 기사 카드 */
  .rel-article { padding: 14px 0; border-bottom: 1px solid var(--border); }
  .rel-article:last-child { border-bottom: none; }
  .rel-article a { font-weight: 600; color: var(--primary); text-decoration: none; font-size: 0.93rem; line-height: 1.5; display: block; }
  .rel-article a:hover { text-decoration: underline; }
  .rel-article .rel-meta { font-size: 0.8rem; color: var(--muted); margin-top: 5px; }
  .rel-article .rel-desc { font-size: 0.84rem; color: #4a5568; margin-top: 4px; line-height: 1.55; }
</style>
</head>
<body>

<!-- HERO -->
<div class="hero">
  <div class="container">
    <h1 id="hero-title">뉴스 대시보드</h1>
    <div class="meta" id="hero-meta"></div>
    <div style="margin-top:12px" id="hero-keywords"></div>
  </div>
</div>

<!-- 추가 검색 바 -->
<div style="background:#fff;border-bottom:2px solid var(--border);padding:10px 0;position:sticky;top:0;z-index:100;box-shadow:0 2px 8px rgba(0,0,0,0.06)">
  <div class="container">
    <div class="d-flex align-items-center gap-2 flex-wrap">
      <span style="font-weight:700;color:var(--primary);white-space:nowrap;font-size:0.95rem">🔍 추가 검색</span>
      <input type="text" id="ns-kw" placeholder="키워드 입력 (콤마로 구분)"
             style="flex:1;min-width:180px;max-width:320px;border-radius:8px;border:1px solid var(--border);padding:6px 12px;font-size:0.9rem"
             onkeydown="if(event.key==='Enter')submitNewSearch()">
      <select id="ns-count" style="border-radius:8px;border:1px solid var(--border);padding:6px 8px;font-size:0.9rem">
        <option value="10">10건</option>
        <option value="30" selected>30건</option>
        <option value="50">50건</option>
        <option value="100">100건</option>
      </select>
      <select id="ns-sort" style="border-radius:8px;border:1px solid var(--border);padding:6px 8px;font-size:0.9rem">
        <option value="date">최신순</option>
        <option value="sim">관련도순</option>
      </select>
      <button onclick="submitNewSearch()"
              style="background:var(--primary);color:white;border:none;border-radius:8px;padding:6px 20px;font-size:0.9rem;font-weight:600;cursor:pointer;white-space:nowrap">
        분석 시작
      </button>
    </div>
  </div>
</div>

<!-- 로딩 오버레이 -->
<div id="loading-overlay" style="display:none;position:fixed;top:0;left:0;width:100%;height:100%;
     background:rgba(0,0,0,0.72);z-index:9999;align-items:center;justify-content:center">
  <div style="background:white;padding:44px 48px;border-radius:16px;text-align:center;
              min-width:320px;box-shadow:0 24px 60px rgba(0,0,0,0.35)">
    <div style="font-size:2.5rem;margin-bottom:14px">📰</div>
    <div style="font-size:1.15rem;font-weight:700;color:#2d3748;margin-bottom:8px">분석 중...</div>
    <div id="loading-msg" style="color:#718096;font-size:0.88rem;margin-bottom:22px;min-height:18px"></div>
    <div style="width:100%;height:5px;background:#e8f0fe;border-radius:3px;overflow:hidden">
      <div class="ld-bar"></div>
    </div>
    <style>
      .ld-bar{height:100%;background:var(--primary);border-radius:3px;
              animation:ldmove 1.4s ease-in-out infinite;width:35%}
      @keyframes ldmove{0%{transform:translateX(-120%)}100%{transform:translateX(390%)}}
    </style>
  </div>
</div>

<div class="container py-4">

  <!-- 요약 + 인사이트 -->
  <div class="row g-3 mb-4">
    <div class="col-md-6">
      <div class="card h-100">
        <div class="card-body">
          <div class="section-title">핵심 요약</div>
          <div class="summary-box" id="overall-summary"></div>
        </div>
      </div>
    </div>
    <div class="col-md-6">
      <div class="card h-100">
        <div class="card-body">
          <div class="section-title">종합 인사이트</div>
          <div class="insight-box" id="insight"></div>
        </div>
      </div>
    </div>
  </div>

  <!-- 핵심 트렌드 -->
  <div class="card mb-4">
    <div class="card-body">
      <div class="section-title">핵심 트렌드</div>
      <div class="row g-3" id="trends-container"></div>
    </div>
  </div>

  <!-- 감성 분석 + 언론사 분포 -->
  <div class="row g-3 mb-4">
    <div class="col-md-5">
      <div class="card h-100">
        <div class="card-body">
          <div class="section-title">감성 분석</div>
          <div class="chart-container" style="height:220px">
            <canvas id="sentimentChart"></canvas>
          </div>
          <div class="sentiment-bar mt-3" id="sentiment-bar"></div>
          <div class="d-flex justify-content-between" style="font-size:0.82rem;color:var(--muted)">
            <span>긍정 <strong id="s-pos" style="color:var(--success)"></strong>%</span>
            <span>중립 <strong id="s-neu" style="color:#95a5a6"></strong>%</span>
            <span>부정 <strong id="s-neg" style="color:var(--danger)"></strong>%</span>
          </div>
          <p class="mt-2 mb-0" style="font-size:0.83rem;color:var(--muted)" id="sentiment-reason"></p>
        </div>
      </div>
    </div>
    <div class="col-md-7">
      <div class="card h-100">
        <div class="card-body">
          <div class="section-title">언론사 분포 (상위 10)</div>
          <div class="chart-container" style="height:260px">
            <canvas id="mediaChart"></canvas>
          </div>
        </div>
      </div>
    </div>
  </div>

  <!-- 주목할 포인트 -->
  <div class="row g-3 mb-4">
    <div class="col-md-5">
      <div class="card h-100">
        <div class="card-body">
          <div class="section-title">주목할 포인트</div>
          <div id="notable-points"></div>
        </div>
      </div>
    </div>
    <div class="col-md-7">
      <div class="card h-100">
        <div class="card-body">
          <div class="section-title">키워드별 주요 이슈</div>
          <div id="keyword-analysis"></div>
        </div>
      </div>
    </div>
  </div>

  <!-- 키워드별 기사 수 -->
  <div class="card mb-4">
    <div class="card-body">
      <div class="section-title">키워드별 수집 기사 수</div>
      <div class="chart-container" style="height:180px">
        <canvas id="kwChart"></canvas>
      </div>
    </div>
  </div>

  <!-- 기사 목록 -->
  <div class="card mb-4">
    <div class="card-body">
      <div class="section-title">수집된 뉴스 기사</div>
      <div class="d-flex gap-3 flex-wrap align-items-center mb-3">
        <input type="text" id="search-input" placeholder="제목 검색...">
        <div class="filter-bar" id="filter-bar"></div>
      </div>
      <div id="articles-list"></div>
      <div id="no-result" style="display:none;text-align:center;padding:30px;color:var(--muted)">
        검색 결과가 없습니다.
      </div>
    </div>
  </div>

</div>

<!-- 관련 기사 모달 -->
<div id="rel-modal" onclick="if(event.target===this)closeRelModal()"
     style="display:none;position:fixed;top:0;left:0;width:100%;height:100%;
            background:rgba(0,0,0,0.65);z-index:8000;align-items:flex-start;
            justify-content:center;padding-top:60px;overflow-y:auto">
  <div style="background:white;border-radius:16px;width:90%;max-width:660px;
              box-shadow:0 24px 60px rgba(0,0,0,0.3);margin-bottom:60px">
    <div style="padding:22px 24px 16px;border-bottom:1px solid var(--border);
                display:flex;justify-content:space-between;align-items:center;position:sticky;top:0;background:white;border-radius:16px 16px 0 0;z-index:1">
      <div>
        <div id="rel-modal-title" style="font-size:1.05rem;font-weight:700;color:var(--text)"></div>
        <div id="rel-modal-count" style="font-size:0.82rem;color:var(--muted);margin-top:2px"></div>
      </div>
      <button onclick="closeRelModal()"
              style="border:none;background:#f0f4f8;border-radius:50%;width:32px;height:32px;
                     font-size:1.1rem;cursor:pointer;color:#555;line-height:1">✕</button>
    </div>
    <div id="rel-modal-list" style="padding:8px 24px 24px;max-height:60vh;overflow-y:auto"></div>
  </div>
</div>

<footer>
  <div class="container">
    네이버 뉴스 수집 + Gemini AI 분석 대시보드 &nbsp;|&nbsp; 생성: <span id="footer-date"></span>
  </div>
</footer>

<script>
const D = /*__APP_DATA__*/;

// ── 헤더 ──
document.getElementById('hero-title').textContent =
  '📰 ' + D.keywords.join(', ') + ' 뉴스 대시보드';
document.getElementById('hero-meta').textContent =
  '수집 일시: ' + D.generated_at + '  |  총 ' + D.total_articles + '건';
document.getElementById('footer-date').textContent = D.generated_at;

const kwDiv = document.getElementById('hero-keywords');
D.keywords.forEach(k => {
  const s = document.createElement('span');
  s.className = 'badge-kw';
  s.textContent = '#' + k;
  kwDiv.appendChild(s);
});

// ── 요약 / 인사이트 ──
document.getElementById('overall-summary').textContent =
  D.analysis.overall_summary || '';
document.getElementById('insight').textContent =
  D.analysis.insight || '';

// ── 트렌드 ──
const trendsEl = document.getElementById('trends-container');
(D.analysis.key_trends || []).forEach((t, i) => {
  const col = document.createElement('div');
  col.className = 'col-md-4';
  col.innerHTML = `
    <div class="trend-card h-100 clickable-card" onclick="showTrend(${i})" title="클릭하면 관련 기사를 볼 수 있습니다">
      <div class="d-flex align-items-center">
        <span class="trend-num">${i+1}</span>
        <span class="trend-title">${t.trend}</span>
        <span class="link-hint">🔗</span>
      </div>
      <div class="trend-desc">${t.description}</div>
    </div>`;
  trendsEl.appendChild(col);
});

// ── 감성 분석 ──
const s = D.stats;
const pos = s.sentiment_pos, neu = s.sentiment_neu, neg = s.sentiment_neg;
document.getElementById('s-pos').textContent = pos;
document.getElementById('s-neu').textContent = neu;
document.getElementById('s-neg').textContent = neg;
document.getElementById('sentiment-reason').textContent =
  D.analysis.sentiment ? D.analysis.sentiment.reason || '' : '';

const bar = document.getElementById('sentiment-bar');
bar.innerHTML = `
  <div class="pos" style="width:${pos}%"></div>
  <div class="neu" style="width:${neu}%"></div>
  <div class="neg" style="width:${neg}%"></div>`;

new Chart(document.getElementById('sentimentChart'), {
  type: 'doughnut',
  data: {
    labels: ['긍정', '중립', '부정'],
    datasets: [{
      data: [pos, neu, neg],
      backgroundColor: ['#2ecc71', '#95a5a6', '#e74c3c'],
      borderWidth: 0,
    }]
  },
  options: {
    responsive: true, maintainAspectRatio: false,
    plugins: {
      legend: { position: 'bottom', labels: { font: { size: 12 } } }
    },
    cutout: '65%'
  }
});

// ── 언론사 차트 ──
new Chart(document.getElementById('mediaChart'), {
  type: 'bar',
  data: {
    labels: s.media_labels,
    datasets: [{
      label: '기사 수',
      data: s.media_counts,
      backgroundColor: '#4dabf7',
      borderRadius: 6,
      borderSkipped: false,
    }]
  },
  options: {
    responsive: true, maintainAspectRatio: false,
    plugins: { legend: { display: false } },
    scales: {
      x: { grid: { display: false } },
      y: { beginAtZero: true, ticks: { stepSize: 1 } }
    }
  }
});

// ── 키워드 기사 수 차트 ──
new Chart(document.getElementById('kwChart'), {
  type: 'bar',
  data: {
    labels: s.keyword_labels,
    datasets: [{
      label: '수집 기사 수',
      data: s.keyword_counts,
      backgroundColor: '#1a73e8',
      borderRadius: 6,
    }]
  },
  options: {
    indexAxis: 'y',
    responsive: true, maintainAspectRatio: false,
    plugins: { legend: { display: false } },
    scales: {
      x: { beginAtZero: true, ticks: { stepSize: 1 } },
      y: { grid: { display: false } }
    }
  }
});

// ── 주목할 포인트 ──
const ptEl = document.getElementById('notable-points');
(D.analysis.notable_points || []).forEach((p, i) => {
  const d = document.createElement('div');
  d.className = 'point-item clickable-card';
  d.setAttribute('onclick', `showPoint(${i})`);
  d.title = '클릭하면 관련 기사를 볼 수 있습니다';
  d.innerHTML = `<span>• ${p}</span><span class="link-hint">🔗</span>`;
  ptEl.appendChild(d);
});

// ── 키워드별 분석 ──
const kaEl = document.getElementById('keyword-analysis');
(D.analysis.keyword_analysis || []).forEach((k, i) => {
  const d = document.createElement('div');
  d.className = 'kw-issue-card clickable-card';
  d.setAttribute('onclick', `showKwArticles(${i})`);
  d.title = '클릭하면 관련 기사를 볼 수 있습니다';
  d.innerHTML = `
    <div class="d-flex align-items-center justify-content-between">
      <div><span class="kw-badge">${k.keyword}</span>
      <span class="kw-count">${k.article_count || ''}건</span></div>
      <span class="link-hint">🔗</span>
    </div>
    <div class="kw-issue">${k.main_issue}</div>`;
  kaEl.appendChild(d);
});

// ── 기사 목록 (필터 + 검색) ──
const articles = D.articles;
const listEl = document.getElementById('articles-list');
const filterBar = document.getElementById('filter-bar');
const searchInput = document.getElementById('search-input');
const noResult = document.getElementById('no-result');

let activeKw = '전체';

function renderArticles() {
  const q = searchInput.value.trim().toLowerCase();
  const filtered = articles.filter(a => {
    const kwMatch = activeKw === '전체' || a.keyword === activeKw;
    const textMatch = !q || a.title.toLowerCase().includes(q) || a.description.toLowerCase().includes(q);
    return kwMatch && textMatch;
  });

  listEl.innerHTML = '';
  noResult.style.display = filtered.length === 0 ? 'block' : 'none';

  filtered.forEach(a => {
    const link = a.link || a.originallink || '#';
    const d = document.createElement('div');
    d.className = 'article-card';
    d.innerHTML = `
      <span class="article-kw">${a.keyword}</span>
      <div>
        <a class="article-title" href="${link}" target="_blank" rel="noopener">${a.title}</a>
      </div>
      <div class="article-desc">${a.description}</div>
      <div class="article-meta">
        ${a.media ? `<span class="media-tag">${a.media}</span>` : ''}
        <span>${a.pub_date}</span>
      </div>`;
    listEl.appendChild(d);
  });
}

// 필터 버튼 생성
['전체', ...D.keywords].forEach(kw => {
  const btn = document.createElement('button');
  btn.className = 'filter-btn' + (kw === '전체' ? ' active' : '');
  btn.textContent = kw === '전체' ? '전체' : `#${kw}`;
  btn.onclick = () => {
    activeKw = kw;
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    renderArticles();
  };
  filterBar.appendChild(btn);
});

searchInput.addEventListener('input', renderArticles);
renderArticles();

// ── 관련 기사 모달 ────────────────────────────────────────────────
function openRelModal(title, filtered) {
  document.getElementById('rel-modal-title').textContent = title;
  document.getElementById('rel-modal-count').textContent = `관련 기사 ${filtered.length}건`;
  const list = document.getElementById('rel-modal-list');

  if (filtered.length === 0) {
    list.innerHTML = '<p style="text-align:center;color:var(--muted);padding:30px 0">관련 기사를 찾을 수 없습니다.</p>';
  } else {
    list.innerHTML = filtered.slice(0, 20).map(a => {
      const link = a.link || a.originallink || '#';
      return `<div class="rel-article">
        <a href="${link}" target="_blank" rel="noopener noreferrer">${a.title}</a>
        ${a.description ? `<div class="rel-desc">${a.description.slice(0,120)}${a.description.length>120?'…':''}</div>` : ''}
        <div class="rel-meta">
          ${a.media ? `<span style="margin-right:10px">📰 ${a.media}</span>` : ''}
          <span>🕐 ${a.pub_date}</span>
          <span style="margin-left:10px;background:#e8f0fe;color:var(--primary);
                       padding:1px 8px;border-radius:10px;font-size:0.75rem">${a.keyword}</span>
        </div>
      </div>`;
    }).join('');
  }
  document.getElementById('rel-modal').style.display = 'flex';
}

function closeRelModal() {
  document.getElementById('rel-modal').style.display = 'none';
}
document.addEventListener('keydown', e => { if (e.key === 'Escape') closeRelModal(); });

// 트렌드 클릭 → 트렌드 제목 키워드로 기사 검색
function showTrend(i) {
  const t = (D.analysis.key_trends || [])[i];
  if (!t) return;
  const words = t.trend.split(/\s+/).filter(w => w.length > 1);
  const matched = D.articles.filter(a =>
    words.some(w => a.title.includes(w) || a.description.includes(w))
  );
  // 매칭 없으면 전체 기사 반환
  openRelModal(`📌 ${t.trend}`, matched.length ? matched : D.articles);
}

// 키워드 분석 클릭 → 해당 키워드 기사 전체
function showKwArticles(i) {
  const k = (D.analysis.keyword_analysis || [])[i];
  if (!k) return;
  const matched = D.articles.filter(a => a.keyword === k.keyword);
  openRelModal(`#${k.keyword} 기사 전체`, matched);
}

// 주목 포인트 클릭 → 포인트 키워드로 기사 검색
function showPoint(i) {
  const pt = (D.analysis.notable_points || [])[i];
  if (!pt) return;
  const words = pt.split(/\s+/).filter(w => w.length > 2).slice(0, 6);
  const matched = D.articles.filter(a =>
    words.some(w => a.title.includes(w) || a.description.includes(w))
  );
  openRelModal(`🔎 ${pt.slice(0,30)}…`, matched.length ? matched : D.articles.slice(0, 10));
}

// ── 추가 검색 ──────────────────────────────────────────────────────
function submitNewSearch() {
  const kw    = document.getElementById('ns-kw').value.trim();
  const count = parseInt(document.getElementById('ns-count').value);
  const sort  = document.getElementById('ns-sort').value;
  if (!kw) { alert('키워드를 입력해주세요.'); return; }

  showOverlay('분석 요청 중...');

  fetch('/analyze', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({keywords: kw, count, sort})
  })
  .then(r => r.json())
  .then(d => {
    if (d.status === 'started') {
      pollStatus();
    } else if (d.status === 'busy') {
      alert('이미 분석이 진행 중입니다. 잠시 후 다시 시도해주세요.');
      hideOverlay();
    } else {
      alert(d.message || '오류가 발생했습니다.');
      hideOverlay();
    }
  })
  .catch(() => {
    alert('뉴스대시보드 프로그램이 실행 중이 아닙니다.\n뉴스대시보드.exe를 먼저 실행해주세요.');
    hideOverlay();
  });
}

function pollStatus() {
  fetch('/status')
  .then(r => r.json())
  .then(d => {
    document.getElementById('loading-msg').textContent = d.message || '';
    if (d.done) {
      location.href = '/dashboard';
    } else if (d.error) {
      alert('오류: ' + d.error);
      hideOverlay();
    } else {
      setTimeout(pollStatus, 2000);
    }
  })
  .catch(() => setTimeout(pollStatus, 3000));
}

function showOverlay(msg) {
  const el = document.getElementById('loading-overlay');
  el.style.display = 'flex';
  document.getElementById('loading-msg').textContent = msg || '';
}

function hideOverlay() {
  document.getElementById('loading-overlay').style.display = 'none';
}
</script>
</body>
</html>"""
