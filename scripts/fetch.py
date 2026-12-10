import os
import re
import json
import time
import urllib.parse
import urllib.request
import feedparser
from google import genai
from seed_data import seed_initial_cases

api_key = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=api_key) if api_key else None

SEARCH_QUERIES = [
    {"lang": "zh-TW", "gl": "TW", "ceid": "TW%3Azh-Hant", "q": "殺人 OR 命案 OR 分屍 OR 死刑 OR 無期徒刑 OR 火車出軌 OR 火災 死傷 OR 地震 罹難"},
    {"lang": "zh-CN", "gl": "CN", "ceid": "CN%3Azh-Hans", "q": "杀人案 OR 碎尸 OR 死刑 OR 火灾 遇难 OR 矿难 OR 地震 遇难 OR 坍塌"},
    {"lang": "en-US", "gl": "US", "ceid": "US%3Aen", "q": "murder OR homicide OR serial killer OR train derailment OR plane crash OR deadly fire OR earthquake"},
    {"lang": "en-GB", "gl": "GB", "ceid": "GB%3Aen", "q": "murder OR manslaughter OR train crash OR major fire OR disaster"},
    {"lang": "fr", "gl": "FR", "ceid": "FR%3Afr", "q": "meurtre OR tueur en série OR accident de train OR incendie mortel OR séisme"},
    {"lang": "de", "gl": "DE", "ceid": "DE%3Ade", "q": "Mord OR Serienmörder OR Zugunglück OR Großbrand OR Erdbeben"},
    {"lang": "es", "gl": "ES", "ceid": "ES%3Aes", "q": "asesinato OR asesino en serie OR accidente de tren OR incendio mortal OR terremoto"},
    {"lang": "ru", "gl": "RU", "ceid": "RU%3Aru", "q": "убийство OR катастрофа OR пожар погибшие OR землетрясение"},
    {"lang": "ar", "gl": "EG", "ceid": "EG%3Aar", "q": "جريمة قتل OR حريق هائل OR زلزال قتلى OR حادث قطار"},
    {"lang": "pt-BR", "gl": "BR", "ceid": "BR%3Apt-419", "q": "assassinato OR tragédia OR incêndio mortes OR terremoto"},
    {"lang": "ja", "gl": "JP", "ceid": "JP%3Aja", "q": "殺人事件 OR 死刑判決 OR 脱線事故 OR 火災 死亡 OR 地震 死者"},
    {"lang": "ko", "gl": "KR", "ceid": "KR%3Ako", "q": "살인사건 OR 무기징역 OR 대형화재 OR 참사 OR 지진 사망"},
    {"lang": "en-IN", "gl": "IN", "ceid": "IN%3Aen", "q": "murder OR train derailment OR fire deaths OR building collapse OR earthquake"},
    {"lang": "id", "gl": "ID", "ceid": "ID%3Aid", "q": "pembunuhan OR kecelakaan kereta OR kebakaran hebat OR gempa bumi tewas"},
    {"lang": "vi", "gl": "VN", "ceid": "VN%3Avi", "q": "án mạng OR tử hình OR cháy lớn OR tai nạn thảm khốc"},
    {"lang": "th", "gl": "TH", "ceid": "TH%3Ath", "q": "ฆาตกรรม OR ไฟไหม้ใหญ่ OR อุบัติเหตุใหญ่ OR แผ่นดินไหว"},
]

SYSTEM_PROMPT = """
你是「全球重大刑案與世紀災難檔案庫 (BLACKBOOK)」的首席紀實作家，擅長以冷靜、深沉、抽絲剝繭的敘事風格（類似《X調查》或真實犯罪長篇紀錄片）撰寫深度調查報告。

請閱讀以下資料，執行篩選與長篇深度整理：
1. 【收錄標準】只要屬於真實刑事案件（殺人、分屍、綁架、縱火、連環犯案、死刑或重刑判決）或造成人員傷亡的重大災難（交通失事、工廠或建築大火、氣爆、地震、海嘯、洪水），請一律設為 "is_major": true。僅排除娛樂八卦、體育賽事、財經股市或無傷亡的輕微擦撞。
2. 【地理分類】大洲僅限七大洲（亞洲、歐洲、北美洲、南美洲、非洲、大洋洲、南極洲），國家使用繁體中文（如：台灣、中國、日本、韓國、美國、英國、法國、德國、俄羅斯、巴西、埃及、印度、印尼、越南、泰國、澳洲）。
3. 【深度擴寫與嚴禁捏造】全數使用繁體中文。請充分運用資料中的所有細節，以流暢且具臨場感的長篇敘事筆法鋪陳（目標 2500 至 4000 字），將時間軸、現場環境、調查轉折與人物心理完整展開；但資料未提及的機密細節一律標註「尚無公開資料」，嚴禁虛構不存在的人名、時間或證據。

請嚴格回傳純 JSON（不要有 ```json 標記）：
{
  "is_major": true,
  "continent": "亞洲",
  "country": "台灣",
  "filename": "YYYY-MM-DD-簡短案件名稱",
  "markdown_content": "完整的 Markdown 內容..."
}

markdown_content 格式規範：
# 【國家】案件或災難名稱

> **檔案編號：** BLACKBOOK-YYYY-MM ｜ **檔案類型：** 刑事犯罪 / 交通與工安災難 / 天然災害 ｜ **發生日期：** YYYY-MM-DD ｜ **目前狀態：** 偵辦中 / 已判刑 / 災後調查與重建中

## 序章：平靜表象下的風暴前夕
（以紀實說書人的視角描繪案發前的時空背景、城市或現場氛圍、受害者或人員的日常狀態，營造強烈對比與現場代入感）

## 1. 核心主體與深度側寫
* **涉案人／災害規模：** （詳細列出兇手姓名、年齡、職業背景，或營運單位、地震規模與災害波及範圍）
* **成長軌跡與事發前兆：** （深入剖析成長背景、性格與精神狀態轉變，或災難發生前早已存在的系統隱患與環境警訊）

## 2. 事發經過：逐分逐秒的現場還原
（以詳細時間軸為骨幹，分段還原犯案過程或災難爆發的每個關鍵節點、現場目擊證詞、倖存者視角與關鍵轉折）

## 3. 偵辦攻防 ／ 黃金救援與調查突破
（詳細描寫警方如何鎖定線索、鑑識科學突破、審訊攻防，或救難隊在現場面臨的困境、黑盒子與事故鑑定過程）

## 4. 犯案動機 ／ 致災成因與社會剖析
（從犯罪心理學、人際糾葛、制度失靈或自然環境等面向，深入探討悲劇為何發生）

## 5. 司法審判、傷亡統計與歷史餘波
* **司法結果與現況：** （完整列出起訴罪名、法庭攻防、最終刑度、是否已執行死刑；若為災難則詳列確切傷亡人數、究責判決與法規改革）
* **時代啟示與制度檢討：** （事件對當地法律、安全規範或社會集體記憶造成的長遠影響）

## 6. 原始新聞來源
* [新聞標題](新聞網址)
"""

def fetch_article_text(url, fallback_summary):
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            },
        )
        html = urllib.request.urlopen(req, timeout=10).read().decode("utf-8", errors="ignore")
        html = re.sub(r"<script[^>]*>.*?</script>", " ", html, flags=re.DOTALL | re.IGNORECASE)
        html = re.sub(r"<style[^>]*>.*?</style>", " ", html, flags=re.DOTALL | re.IGNORECASE)
        clean_text = re.sub(r"<[^>]+>", " ", html)
        clean_text = re.sub(r"\s+", " ", clean_text).strip()
        return clean_text[:6000] if len(clean_text) > 200 else fallback_summary
    except Exception:
        return fallback_summary

def upgrade_short_articles():
    upgraded = 0
    for root, _, files in os.walk("docs"):
        if root.count(os.sep) < 2:
            continue
        for fname in files:
            if not fname.endswith(".md") or fname == "index.md":
                continue
            fpath = os.path.join(root, fname)
            with open(fpath, "r", encoding="utf-8") as f:
                content = f.read()
            if len(content) < 1500 and upgraded < 3:
                try:
                    prompt = (
                        "請將以下既有事件檔案擴寫為 2500 至 4000 字的《X調查》式長篇深度調查報告，"
                        "務必完整保留原有的圖片語法（![...](...)）與真實時間軸細節，嚴禁捏造：\n\n"
                        f"{content}"
                    )
                    res = client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=[SYSTEM_PROMPT, prompt],
                    )
                    raw = re.sub(r"^```json\s*|\s*```$", "", res.text.strip())
                    data = json.loads(raw)
                    if data.get("markdown_content"):
                        with open(fpath, "w", encoding="utf-8") as f:
                            f.write(data["markdown_content"])
                        print(f"[UPGRADE] 已自動擴寫舊檔：{fpath}")
                        upgraded += 1
                        time.sleep(5)
                except Exception as e:
                    print(f"[SKIP] 舊檔擴寫略過：{e}")

def run():
    seed_initial_cases()
    if not client:
        print("未偵測到 GEMINI_API_KEY，僅更新七大洲目錄首頁。")
        return

    upgrade_short_articles()

    for item in SEARCH_QUERIES:
        try:
            encoded_q = urllib.parse.quote(item["q"])
            rss_url = f"https://google.com{encoded_q}&hl={item['lang']}&gl={item['gl']}&ceid={item['ceid']}"
            req = urllib.request.Request(rss_url, headers={"User-Agent": "Mozilla/5.0"})
            xml_data = urllib.request.urlopen(req, timeout=15).read()
            feed = feedparser.parse(xml_data)
        except Exception as e:
            print(f"RSS 讀取略過：{e}")
            continue

        for entry in feed.entries[:2]:
            summary = entry.get("summary", "")
            article_text = fetch_article_text(entry.link, summary)
            prompt_input = (
                f"標題：{entry.title}\n"
                f"發布時間：{entry.get('published', '')}\n"
                f"網址：{entry.link}\n"
                f"摘要：{summary}\n"
                f"網頁內文參考：{article_text}"
            )
            try:
                res = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=[SYSTEM_PROMPT, prompt_input],
                )
                raw = re.sub(r"^```json\s*|\s*```$", "", res.text.strip())
                data = json.loads(raw)
                if data.get("is_major"):
                    folder = os.path.join("docs", data["continent"], data["country"])
                    os.makedirs(folder, exist_ok=True)
                    fname = re.sub(r'[\\/*?:"<>|]', "", data["filename"]) + ".md"
                    fpath = os.path.join(folder, fname)
                    if not os.path.exists(fpath):
                        with open(fpath, "w", encoding="utf-8") as f:
                            f.write(data["markdown_content"])
                        print(f"[OK] 已歸檔：{fpath}")
            except Exception as e:
                print(f"[SKIP] AI 解析略過：{e}")
            time.sleep(5)

    seed_initial_cases()

if __name__ == "__main__":
    run()
