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
你是「全球重大刑案與世紀災難檔案庫 (BLACKBOOK)」的首席研究員。
請閱讀以下新聞，執行篩選與結構化整理：
1. 【收錄標準】只要新聞屬於真實刑事案件（殺人、分屍、綁架、縱火、死刑或重刑判決）或造成人員傷亡的重大災難（交通失事、工廠或建築大火、氣爆、地震、海嘯、洪水），請一律設為 "is_major": true。僅排除娛樂八卦、體育賽事、財經股市或無傷亡的輕微擦撞。
2. 【地理分類】大洲僅限（亞洲、歐洲、北美洲、南美洲、非洲、大洋洲），國家使用繁體中文（如：台灣、中國、日本、韓國、美國、英國、法國、德國、俄羅斯、巴西、埃及、印度、印尼、越南、泰國、澳洲）。
3. 【嚴禁捏造】全數使用繁體中文，新聞未提及的細節（如家庭背景或動機）請填「尚無公開資料」，嚴禁腦補。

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

> **檔案類型：** 刑事犯罪 / 交通與工安災難 / 天然災害 ｜ **發生日期：** YYYY-MM-DD ｜ **目前狀態：** 偵辦中 / 已判刑 / 災後調查與重建中

## 1. 核心主體與背景
* **涉案人／災害規模：** （兇手姓名年齡、或營運單位、或地震規模與火災範圍）
* **家庭背景與事發前兆：** （成長背景、精神狀態，或事發前的系統隱患與環境成因）

## 2. 犯案動機 ／ 致災主因
* （詳細說明犯案動機，或事故與天災的直接成因）

## 3. 完整事件時間線
* **YYYY-MM-DD：** 事發經過與關鍵轉折
* **後續發展：** 逮捕、救援、調查或審判進度

## 4. 判案結果 ／ 傷亡與制度檢討
* **司法結果與現況：** （判刑結果、是否已執行死刑或死亡；若為災難則寫明傷亡人數、究責判決與法規改革）

## 5. 原始新聞來源
* [新聞標題](新聞網址)
"""

def run():
    seed_initial_cases()
    if not client:
        print("未偵測到 GEMINI_API_KEY，僅建立初始檔案。")
        return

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
            prompt_input = f"標題：{entry.title}\n發布時間：{entry.get('published', '')}\n網址：{entry.link}\n摘要：{entry.get('summary', '')}"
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

if __name__ == "__main__":
    run()
