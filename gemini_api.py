import json
import os
import re
import ssl
import time


def analyze_news(articles, keywords, api_key):
    # 회사 네트워크 SSL 검사 우회
    ssl._create_default_https_context = ssl._create_unverified_context

    from google import genai

    client = genai.Client(api_key=api_key)

    # 기사 요약본 구성 (토큰 절약: 기사당 200자)
    lines = []
    for i, a in enumerate(articles[:80], 1):
        lines.append(
            f"[{i}] 키워드:{a['keyword']} | 제목:{a['title']} | "
            f"내용:{a['description'][:200]} | 언론사:{a['media']} | 날짜:{a['pub_date']}"
        )
    articles_text = '\n'.join(lines)

    prompt = f"""다음은 '{', '.join(keywords)}' 키워드로 수집한 네이버 뉴스 기사입니다.

{articles_text}

위 뉴스를 분석하여 아래 형식의 JSON만 출력하세요. 설명 없이 JSON만 출력합니다.

{{
  "overall_summary": "전체 뉴스 3줄 핵심 요약 (개행없이 한 문단)",
  "key_trends": [
    {{"trend": "트렌드 제목", "description": "구체적 설명 2~3문장"}},
    {{"trend": "트렌드 제목", "description": "구체적 설명 2~3문장"}},
    {{"trend": "트렌드 제목", "description": "구체적 설명 2~3문장"}}
  ],
  "keyword_analysis": [
    {{"keyword": "키워드명", "main_issue": "이 키워드 관련 주요 이슈 2~3문장"}}
  ],
  "sentiment": {{
    "positive": 긍정비율(0~100 정수),
    "neutral": 중립비율(0~100 정수),
    "negative": 부정비율(0~100 정수),
    "reason": "감성 비율 판단 근거 한 문장"
  }},
  "notable_points": [
    "주목할 포인트 1",
    "주목할 포인트 2",
    "주목할 포인트 3",
    "주목할 포인트 4"
  ],
  "insight": "종합 인사이트: 현황과 시사점을 4~5문장으로 작성"
}}"""

    last_err = None
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
            )
            raw = response.text.strip()
            break
        except Exception as e:
            last_err = e
            if '429' in str(e) or 'quota' in str(e).lower() or 'rate' in str(e).lower():
                wait = 15 * (attempt + 1)
                time.sleep(wait)
            else:
                raise
    else:
        raise Exception(f'Gemini API 재시도 3회 실패: {last_err}')

    # 코드블록 제거
    raw = re.sub(r'^```(?:json)?\s*', '', raw)
    raw = re.sub(r'\s*```$', '', raw)

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r'\{.*\}', raw, re.DOTALL)
        if match:
            return json.loads(match.group())
        raise Exception(f'Gemini 응답 JSON 파싱 실패.\n응답 내용: {raw[:300]}')
