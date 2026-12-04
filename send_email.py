"""
③ HTML 메일 보내기
brief.json을 뉴스레터 모양의 HTML로 만들어 Gmail로 보냅니다.
보내기 전에 brief.html 파일로도 저장하니, 브라우저로 열어 미리 볼 수 있어요.

.env 파일에 아래 항목이 필요해요:
    GMAIL_ADDRESS=보내는_지메일_주소
    GMAIL_APP_PASSWORD=16자리_앱_비밀번호
    TO_ADDRESS=받을_메일_주소   (비워두면 나에게 보냄)

실행 방법:
    python send_email.py
"""

import json
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from html import escape

from dotenv import load_dotenv

load_dotenv()

INPUT_FILE = "brief.json"
PREVIEW_FILE = "brief.html"

# 분야별 태그 색깔 (배경색, 글자색) - 시안과 같은 색
TAG_COLORS = {
    "거시경제": ("#E0E7FF", "#1E3A8A"),
    "산업": ("#DCFCE7", "#166534"),
    "기업": ("#F3E8FF", "#6B21A8"),
    "회계·감사·규제": ("#FFEDD5", "#9A3412"),
    "떠오르는 화두": ("#FCE7F3", "#9D174D"),
}
CATEGORY_ORDER = list(TAG_COLORS.keys())


def article_html(a):
    """기사 하나를 카드 모양 HTML로 만들어요. (메일은 CSS를 태그에 직접 써야 잘 보여요)"""
    bg, fg = TAG_COLORS.get(a.get("category"), ("#EEEEEA", "#3F434B"))
    return f"""
    <tr><td style="padding:0 0 16px 0;">
      <table width="100%" cellpadding="0" cellspacing="0" style="background:#FFFFFF;border:1px solid #E4E4DF;border-radius:14px;">
        <tr><td style="padding:22px;">
          <span style="display:inline-block;font-size:12px;font-weight:700;padding:4px 10px;border-radius:999px;background:{bg};color:{fg};">{escape(a.get('category', ''))}</span>
          <span style="font-size:12px;color:#6B7079;margin-left:8px;">{escape(a.get('source', ''))}</span>
          <h2 style="margin:12px 0 8px 0;font-size:18px;line-height:1.45;color:#16181D;">{escape(a.get('title', ''))}</h2>
          <p style="margin:0 0 14px 0;font-size:14px;line-height:1.7;color:#3F434B;">{escape(a.get('summary', ''))}</p>
          <table width="100%" cellpadding="0" cellspacing="0">
            <tr><td style="background:#F6F6F3;border-radius:10px;padding:12px 14px;">
              <div style="font-size:12px;font-weight:700;color:#5A5F69;margin-bottom:4px;">왜 중요한가</div>
              <div style="font-size:14px;line-height:1.6;color:#2A2E35;">{escape(a.get('why', ''))}</div>
            </td></tr>
            <tr><td style="height:8px;"></td></tr>
            <tr><td style="background:#FFF4EC;border-radius:10px;padding:12px 14px;">
              <div style="font-size:12px;font-weight:700;color:#9A3412;margin-bottom:4px;">회계사 관점 포인트</div>
              <div style="font-size:14px;line-height:1.6;color:#2A2E35;">{escape(a.get('cpa_point', ''))}</div>
            </td></tr>
          </table>
          <a href="{escape(a.get('link', '#'))}" style="display:inline-block;margin-top:14px;font-size:14px;font-weight:700;color:#1E3A8A;text-decoration:none;">원문 기사 보기 →</a>
        </td></tr>
      </table>
    </td></tr>"""


def build_html(brief):
    """브리핑 전체를 HTML 메일 한 통으로 만들어요."""
    articles = sorted(
        brief.get("articles", []),
        key=lambda a: CATEGORY_ORDER.index(a["category"]) if a.get("category") in CATEGORY_ORDER else 99,
    )
    cards = "".join(article_html(a) for a in articles)
    term = brief.get("term", {})

    return f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><title>Morning Brief {escape(brief.get('date', ''))}</title></head>
<body style="margin:0;padding:0;background:#F6F6F3;font-family:'Apple SD Gothic Neo','Malgun Gothic',sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#F6F6F3;">
<tr><td align="center" style="padding:28px 12px;">
<table width="640" cellpadding="0" cellspacing="0" style="max-width:640px;width:100%;">

  <!-- 머리말 -->
  <tr><td style="background:#1E3A8A;border-radius:16px;padding:28px;">
    <div style="font-size:13px;font-weight:700;color:#C7D2FE;letter-spacing:1px;">MORNING BRIEF · {escape(brief.get('date', ''))}</div>
    <div style="font-size:22px;line-height:1.5;font-weight:700;color:#FFFFFF;margin-top:10px;">{escape(brief.get('headline', ''))}</div>
    <div style="font-size:13px;color:#C7D2FE;margin-top:12px;">기사 {len(articles)}건 · 읽는 시간 약 5분</div>
  </td></tr>
  <tr><td style="height:20px;"></td></tr>

  <!-- 기사 카드 -->
  {cards}

  <!-- 오늘의 용어 -->
  <tr><td style="background:#FFFFFF;border:1px solid #E4E4DF;border-radius:14px;padding:22px;">
    <div style="font-size:13px;font-weight:700;color:#1E3A8A;">오늘의 경제·회계 용어</div>
    <div style="font-size:20px;font-weight:700;color:#16181D;margin:6px 0;">{escape(term.get('word', ''))}</div>
    <div style="font-size:14px;line-height:1.7;color:#3F434B;">{escape(term.get('explanation', ''))}</div>
  </td></tr>
  <tr><td style="height:16px;"></td></tr>

  <!-- 생각해볼 질문 -->
  <tr><td style="background:#FFF4EC;border-radius:14px;padding:22px;">
    <div style="font-size:13px;font-weight:700;color:#9A3412;">오늘 생각해볼 질문</div>
    <div style="font-size:15px;line-height:1.7;color:#16181D;margin-top:6px;">{escape(brief.get('question', ''))}</div>
  </td></tr>

  <!-- 꼬리말 -->
  <tr><td style="padding:20px 4px;font-size:12px;line-height:1.7;color:#6B7079;">
    Python · Claude API로 자동 생성된 브리핑입니다. 요약은 AI 초안이므로 중요한 내용은 원문 링크로 확인하세요.
  </td></tr>

</table>
</td></tr>
</table>
</body></html>"""


def send(html, subject):
    sender = os.getenv("GMAIL_ADDRESS")
    password = (os.getenv("GMAIL_APP_PASSWORD") or "").replace(" ", "")  # 띄어쓰기 제거
    to = os.getenv("TO_ADDRESS") or sender

    if not sender or not password:
        print("[오류] .env 파일에 GMAIL_ADDRESS 또는 GMAIL_APP_PASSWORD가 없어요.")
        return False

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to
    msg.attach(MIMEText("HTML 메일을 지원하는 앱에서 열어주세요.", "plain", "utf-8"))
    msg.attach(MIMEText(html, "html", "utf-8"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender, password)
        server.send_message(msg)
    print(f"메일 발송 완료 → {to}")
    return True


def main():
    with open(INPUT_FILE, encoding="utf-8") as f:
        brief = json.load(f)

    html = build_html(brief)
    with open(PREVIEW_FILE, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"미리보기 저장 → {PREVIEW_FILE} (더블클릭하면 브라우저로 열려요)")

    subject = f"[Morning Brief] {brief.get('date', '')} | {brief.get('headline', '')[:40]}"
    send(html, subject)


if __name__ == "__main__":
    main()
