"""
① 뉴스 가져오기
여러 언론사 RSS에서 최근 기사를 모아 news.json 파일로 저장합니다.

실행 방법:
    pip install feedparser
    python fetch_news.py
"""

import json
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import feedparser

# ---------------------------------------------------------------
# 1. 설정: 가져올 RSS 주소 (분야 이름: 주소 목록)
#    작동하지 않는 주소가 있으면 실행 결과에 [실패]로 표시돼요.
# ---------------------------------------------------------------
FEEDS = {
    "거시경제": [
        "https://www.yna.co.kr/rss/economy.xml",           # 연합뉴스 경제
        "https://www.businesspost.co.kr/rss/Article_5.xml",  # 비즈니스포스트 시장과머니
    ],
    "산업": [
        "https://www.businesspost.co.kr/rss/Article_3.xml",  # 비즈니스포스트 기업과산업
    ],
    "기업": [
        "https://www.businesspost.co.kr/rss/Article_4.xml",  # 비즈니스포스트 금융
    ],
}

# 회계·감사·규제 뉴스는 전용 RSS가 거의 없어서
# 구글 뉴스 검색 결과를 RSS로 가져와요. 키워드는 자유롭게 바꿔도 돼요.
SEARCH_KEYWORDS = {
    "회계·감사·규제": ["회계기준", "외부감사", "금융감독원 회계", "회계법인"],
}

HOURS_BACK = 24          # 최근 몇 시간 기사까지 가져올지
MAX_PER_FEED = 15        # 주소 하나당 최대 기사 수
OUTPUT_FILE = "news.json"

KST = timezone(timedelta(hours=9))


def google_news_url(keyword):
    """키워드로 구글 뉴스 검색 RSS 주소를 만들어요."""
    return f"https://news.google.com/rss/search?q={quote(keyword)}+when:1d&hl=ko&gl=KR&ceid=KR:ko"


def parse_time(entry):
    """기사 발행 시각을 한국 시간으로 바꿔요. 시간이 없으면 None."""
    t = entry.get("published_parsed") or entry.get("updated_parsed")
    if not t:
        return None
    return datetime.fromtimestamp(time.mktime(t), tz=timezone.utc).astimezone(KST)


def clean_summary(text, limit=300):
    """요약문에서 HTML 태그를 대충 걷어내고 길이를 자릅니다."""
    import re
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


def fetch(category, url, since):
    """RSS 주소 하나에서 기사를 가져와요."""
    feed = feedparser.parse(url)
    if feed.bozo and not feed.entries:
        print(f"  [실패] {url}")
        return []

    articles = []
    for entry in feed.entries[:MAX_PER_FEED]:
        published = parse_time(entry)
        if published and published < since:
            continue  # 너무 오래된 기사는 건너뜀
        articles.append({
            "category": category,
            "title": entry.get("title", "").strip(),
            "link": entry.get("link", ""),
            "summary": clean_summary(entry.get("summary", "")),
            # 구글 뉴스는 기사마다 실제 언론사 이름이 따로 들어 있어서 그걸 우선 사용
            "source": (entry.get("source") or {}).get("title") or feed.feed.get("title", ""),
            "published": published.strftime("%Y-%m-%d %H:%M") if published else "",
        })
    print(f"  [성공] {len(articles):>2}건  {feed.feed.get('title', url)}")
    return articles


def main():
    since = datetime.now(KST) - timedelta(hours=HOURS_BACK)
    print(f"{since:%m/%d %H:%M} 이후 기사를 가져옵니다.\n")

    all_articles = []
    for category, urls in FEEDS.items():
        print(f"[{category}]")
        for url in urls:
            all_articles += fetch(category, url, since)

    for category, keywords in SEARCH_KEYWORDS.items():
        print(f"[{category}]")
        for kw in keywords:
            all_articles += fetch(category, google_news_url(kw), since)

    # 제목이 같은 기사(중복) 제거
    seen, unique = set(), []
    for a in all_articles:
        key = a["title"].replace(" ", "")
        if key and key not in seen:
            seen.add(key)
            unique.append(a)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(unique, f, ensure_ascii=False, indent=2)

    print(f"\n총 {len(unique)}건 저장 완료 → {OUTPUT_FILE}")
    print("\n[미리보기]")
    for a in unique[:5]:
        print(f" - ({a['category']}) {a['title']}")


if __name__ == "__main__":
    main()
