"""
② Claude로 요약하기
news.json의 기사들 중 중요한 기사를 Claude가 골라 요약하고,
회계사 관점 포인트를 붙여 brief.json으로 저장합니다.

실행 방법:
    pip install anthropic python-dotenv
    python summarize.py
"""

import json
import os
import re
from pathlib import Path
from datetime import datetime, timedelta, timezone

from anthropic import Anthropic
from dotenv import load_dotenv

# .env 파일에서 API 키를 읽어와요 (키를 코드에 직접 쓰지 않기 위해)
load_dotenv()

MODEL = "claude-sonnet-5-5"   # 품질과 비용의 균형이 좋은 모델
INPUT_FILE = "news.json"
OUTPUT_FILE = "brief.json"
ARCHIVE_DIR = Path("docs/data")   # 웹사이트가 읽는 날짜별 브리핑 저장 폴더
KST = timezone(timedelta(hours=9))

PROMPT = """당신은 곧 회계법인에 입사할 신입 공인회계사를 위한 아침 경제 브리핑 편집자입니다.
아래는 지난 24시간 동안 수집한 기사 목록(JSON)입니다.

[할 일]
1. 신입 회계사가 알아야 할 중요한 기사 8~10개를 고르세요.
   - 거시경제, 산업, 기업, 회계·감사·규제, 떠오르는 화두 분야가 고르게 섞이도록
   - 같은 사건을 다룬 기사는 하나만
   - 단순 인사·행사·홍보성 기사는 제외
2. 고른 기사의 분야를 다시 정확하게 분류하세요.
   (분야는 반드시 다음 중 하나: 거시경제, 산업, 기업, 회계·감사·규제, 떠오르는 화두)
3. 각 기사에 대해 작성하세요.
   - summary: 핵심 내용 2~3문장 (기사 문장을 베끼지 말고 직접 요약)
   - why: 왜 중요한가 1문장
   - cpa_point: 회계사 관점 포인트 1문장 (재무제표, 감사, 밸류에이션에 어떤 영향을 줄 수 있는지)
4. 오늘 전체 흐름을 한 문장으로 요약한 headline,
   오늘 기사와 관련된 경제·회계 용어 1개와 쉬운 설명,
   오늘 생각해볼 질문 1개를 작성하세요.
5. 오늘 브리핑의 핵심 키워드 3~5개를 뽑으세요.
   - 짧은 명사 형태로 (예: 금리, 환율, 반도체, 회계기준, 공정가치)
   - 날마다 같은 주제는 같은 단어로 써서 추이를 비교할 수 있게 하세요.

[중요]
- 기사 목록에 없는 내용은 지어내지 마세요.
- 반드시 아래 JSON 형식으로만 답하세요. 다른 말은 쓰지 마세요.

{
  "headline": "...",
  "articles": [
    {"category": "...", "title": "...", "summary": "...", "why": "...",
     "cpa_point": "...", "source": "...", "link": "..."}
  ],
  "term": {"word": "...", "explanation": "..."},
  "question": "...",
  "keywords": ["...", "..."]
}

[기사 목록]
"""


def extract_json(text):
    """Claude 답변에서 JSON 부분만 꺼내요 (```json ... ``` 으로 감싸져 와도 처리)."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("답변에서 JSON을 찾지 못했어요:\n" + text[:500])
    return json.loads(match.group(0))


def save_archive(brief):
    """웹사이트용으로 docs/data/날짜.json에 저장하고, 목록(index.json)을 갱신해요."""
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    date = brief["date"]
    with open(ARCHIVE_DIR / f"{date}.json", "w", encoding="utf-8") as f:
        json.dump(brief, f, ensure_ascii=False, indent=2)

    index_file = ARCHIVE_DIR / "index.json"
    index = []
    if index_file.exists():
        with open(index_file, encoding="utf-8") as f:
            index = json.load(f)
    index = [d for d in index if d["date"] != date]   # 같은 날짜는 새것으로 교체
    index.append({"date": date, "headline": brief.get("headline", ""),
                  "count": len(brief.get("articles", []))})
    index.sort(key=lambda d: d["date"], reverse=True)  # 최신 날짜가 위로
    with open(index_file, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)
    print(f"웹사이트용 저장 → {ARCHIVE_DIR / (date + '.json')}")


def main():
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("[오류] .env 파일에 ANTHROPIC_API_KEY가 없어요. 설정을 확인해 주세요.")
        return

    with open(INPUT_FILE, encoding="utf-8") as f:
        news = json.load(f)
    print(f"{len(news)}건의 기사를 Claude에게 보냅니다...")

    # 토큰 절약: 필요한 정보만 골라서 보내요
    slim = [
        {"category": a["category"], "title": a["title"], "summary": a["summary"],
         "source": a["source"], "link": a["link"]}
        for a in news
    ]

    client = Anthropic()  # ANTHROPIC_API_KEY 환경변수를 자동으로 사용
    response = client.messages.create(
        model=MODEL,
        max_tokens=16000,
        messages=[{"role": "user", "content": PROMPT + json.dumps(slim, ensure_ascii=False)}],
    )

    # 답변에는 '생각 과정(thinking)' 블록과 '본문(text)' 블록이 함께 올 수 있어요.
    # 그중 본문(text) 블록만 모아서 사용해요.
    text = "".join(block.text for block in response.content if block.type == "text")
    if response.stop_reason == "max_tokens":
        print("[주의] 답변이 길어서 중간에 잘렸어요. max_tokens 값을 늘려주세요.")
    brief = extract_json(text)
    brief["date"] = datetime.now(KST).strftime("%Y-%m-%d")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(brief, f, ensure_ascii=False, indent=2)
    save_archive(brief)

    # 사용량 확인 (비용 감 잡기용)
    u = response.usage
    print(f"사용 토큰: 입력 {u.input_tokens:,} / 출력 {u.output_tokens:,}")

    print(f"\n저장 완료 → {OUTPUT_FILE}\n")
    print(f"■ 오늘의 한 줄: {brief['headline']}\n")
    for i, a in enumerate(brief["articles"], 1):
        print(f"{i}. [{a['category']}] {a['title']}")
        print(f"   - {a['summary']}")
        print(f"   - 회계사 포인트: {a['cpa_point']}\n")
    print(f"■ 오늘의 용어: {brief['term']['word']} - {brief['term']['explanation']}")
    print(f"■ 생각해볼 질문: {brief['question']}")


if __name__ == "__main__":
    main()
