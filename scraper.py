import re
import httpx
from bs4 import BeautifulSoup


def scrape_lp(url: str) -> str:
    headers = {"User-Agent": "Mozilla/5.0 (compatible; LPAnalyzer/1.0)"}
    with httpx.Client(follow_redirects=True, timeout=20) as client:
        response = client.get(url, headers=headers)
        response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    title = soup.title.string.strip() if soup.title else ""

    meta_desc = ""
    meta_tag = soup.find("meta", attrs={"name": "description"})
    if meta_tag:
        meta_desc = meta_tag.get("content", "")

    headings = [
        f"[{h.name.upper()}] {h.get_text(strip=True)}"
        for h in soup.find_all(["h1", "h2", "h3", "h4"])
    ]

    buttons = []
    for tag in soup.find_all(["button", "a"]):
        text = tag.get_text(strip=True)
        if text and len(text) < 60:
            buttons.append(text)
    buttons = list(dict.fromkeys(buttons))[:20]

    videos = []
    for iframe in soup.find_all("iframe"):
        src = iframe.get("src", "")
        if "youtube" in src or "youtu.be" in src:
            videos.append(f"YouTube: {src}")
        elif "vimeo" in src:
            videos.append(f"Vimeo: {src}")
    if soup.find("video"):
        videos.append("HTML5 video 要素あり")

    for tag in soup(["script", "style", "noscript", "header", "footer", "nav"]):
        tag.decompose()

    body_text = soup.get_text(separator="\n", strip=True)

    number_lines = [
        line.strip()
        for line in body_text.splitlines()
        if re.search(r"\d{2,}", line) and len(line.strip()) < 120
    ][:20]

    body_preview = body_text[:8000]

    sections = [
        f"【タイトル】\n{title}",
        f"【メタ説明】\n{meta_desc}",
        "【見出し一覧】\n" + "\n".join(headings) if headings else "",
        "【CTA・ボタンテキスト】\n" + "\n".join(buttons) if buttons else "",
        "【動画要素】\n" + "\n".join(videos) if videos else "【動画要素】\nなし",
        "【数値・実績らしき記述（抜粋）】\n" + "\n".join(number_lines) if number_lines else "",
        f"【本文（最大8000文字）】\n{body_preview}",
    ]

    return "\n\n".join(s for s in sections if s)
