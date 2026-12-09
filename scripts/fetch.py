import os
import re
import json
import time
import urllib.parse
import urllib.request
import feedparser
from google import genai

api_key = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=api_key) if api_key else None

SEARCH_QUERIES = [
    # 1. 台灣（繁體中文）
    {"lang": "zh-TW", "gl": "TW", "ceid": "TW%3Azh-Hant", "q": "殺人 OR 命案 OR 分屍 OR 死刑 OR 火車出軌 OR 重大火災 OR 地震 罹難"},
    # 2. 中國與港澳（簡體中文）
    {"lang": "zh-CN", "gl": "CN", "ceid": "CN%3Azh-Hans", "q": "杀人案 OR 碎尸 OR 死刑 OR 重大火灾 OR 矿难 OR 地震 遇难 OR 坍塌"},
    # 3. 美國與全球英語新聞（北美、大洋洲、國際通訊社）
    {"lang": "en-US", "gl": "US", "ceid": "US%3Aen", "q": "murder sentenced OR serial killer OR train derailment OR plane crash OR deadly fire OR earthquake deaths"},
    # 4. 英國（歐洲英語區）
    {"lang": "en-GB", "gl": "GB", "ceid": "GB%3Aen", "q": "murder sentenced OR serial killer OR train crash OR major fire OR disaster"},
    # 5. 法國（西歐與法語非洲區）
    {"lang": "fr", "gl": "FR", "ceid": "FR%3Afr", "q": "meurtre condamné OR tueur en série OR accident de train OR incendie mortel OR séisme"},
    # 6. 德國（中歐德語區）
    {"lang": "de", "gl": "DE", "ceid": "DE%3Ade", "q": "Mord verurteilt OR Serienmörder OR Zugunglück OR Großbrand OR Erdbeben Tote"},
    # 7. 西班牙與拉丁美洲（西語區）
    {"lang": "es", "gl": "ES", "ceid": "ES%3Aes", "q": "asesinato condenado OR asesino en serie OR accidente de tren OR incendio mortal OR terremoto muertos"},
    # 8. 俄羅斯與東歐（俄語區）
    {"lang": "ru", "gl": "RU", "ceid": "RU%3Aru", "q": "убийство приговор OR катастрофа OR пожар погибшие OR землетрясение"},
    # 9. 中東與北非（阿拉伯語區）
    {"lang": "ar", "gl": "EG", "ceid": "EG%3Aar", "q": "جريمة قتل OR حريق هائل OR زلزال قتلى OR حادث قطار"},
    # 10. 巴西與葡語區（南美洲）
    {"lang": "pt-BR", "gl": "BR", "ceid": "BR%3Apt-419", "q": "assassinato condenado OR tragédia OR incêndio mortes OR terremoto"},
    # 11. 日本（日語）
    {"lang": "ja", "gl": "JP", "ceid": "JP%3Aja", "q": "殺人事件 OR 死刑判決 OR 脱線事故 OR 火災 死亡 OR 地震 死者"},
    # 12. 韓國（韓語）
    {"lang": "ko", "gl": "KR", "ceid": "KR%3Ako", "q": "살인사건 OR 무기징역 OR 대형화재 OR 참사 OR 지진 사망"},
    # 13. 印度與南亞（英語／印地語）
    {"lang": "en-IN", "gl": "IN", "ceid": "IN%3Aen", "q": "murder sentenced OR train derailment OR fire deaths OR building collapse OR earthquake"},
    # 14. 印尼與馬來語區（東南亞群島與地震火環帶）
    {"lang": "id", "gl": "ID", "ceid": "ID%3Aid", "q": "pembunuhan divonis OR kecelakaan kereta OR kebakaran hebat OR gempa bumi tewas"},
    # 15. 越南（中南半島）
    {"lang": "vi", "gl": "VN", "ceid": "VN%3Avi", "q": "án mạng OR tử hình OR cháy lớn OR tai nạn thảm khốc"},
    # 16. 泰國（東南亞）
    {"lang": "th", "gl": "TH", "ceid": "TH%3Ath", "q": "ฆาตกรรม ประหารชีวิต OR ไฟไหม้ใหญ่ OR อุบัติเหตุใหญ่ OR แผ่นดินไหว"},
]

SYSTEM_PROMPT = """
你是「全球重大刑案與世紀災難檔案庫 (BLACKBOOK)」的首席研究員。
請閱讀以下新聞，執行嚴格篩選與結構化整理：
1. 【重大性過濾】必須是重大刑事案件（殺人、分屍、連環案、死刑/無期徒刑）或重大災難（火車/空難、大型火災、毀滅性地震天災）。一般小車禍或輕微犯罪請回傳 {"is_major": false}。
2. 【地理分類】大洲僅限（亞洲、歐洲、北美洲、南美洲、非洲、大洋洲），國家使用繁體中文（如：台灣、中國、日本、韓國、美國、英國、法國、德國、俄羅斯、巴西、埃及、印度、印尼、越南、泰國）。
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

def seed_initial_cases():
    samples = {
        "docs/亞洲/韓國/2003-02-18-大邱地鐵縱火案.md": """# 【韓國】大邱地鐵縱火案

> **檔案類型：** 刑事犯罪 ／ 重大公共火災災難 ｜ **發生日期：** 2003-02-18 ｜ **目前狀態：** 兇手無期徒刑（已病故）

## 1. 核心主體與背景
* **涉案人：** 金大漢（時年 56 歲，前計程車司機）
* **家庭與精神背景：** 2001 年因腦中風導致右側肢體偏癱並出現嚴重憂鬱傾向，對醫療結果不滿且產生強烈厭世與報復社會心理，曾多次揚言要拉人陪葬。

## 2. 犯案動機 ／ 致災主因
* **犯案動機：** 因病痛與對社會不滿產生報復心態，預謀在人潮密集的地鐵車廂內縱火自殺並製造大規模傷亡。
* **災難擴大主因：** 列車車廂內裝採用易燃材料（產生大量劇毒濃煙），且對向進站的 1080 號列車司機與行控中心應變失當，未及時疏散乘客並拔走主控鑰匙導致車門鎖死。

## 3. 完整事件時間線
* **2003-02-18 09:53：** 金大漢於大邱地鐵 1 號線中央路站 1079 號列車內，使用打火機點燃裝有汽油的牛奶瓶，火勢迅速吞噬車廂。
* **2003-02-18 09:57：** 對向 1080 號列車駛入同一月台，遭濃煙波及並斷電，多數罹難者集中於此列車內。事件共造成 **192 人死亡、148 人受傷**。
* **2003-08-06：** 大邱地方法院一審判處金大漢無期徒刑（檢方求處死刑，法院考量其精神與身心障礙狀態改判無期）。

## 4. 判案結果 ／ 傷亡與制度檢討
* **司法結果與現況：** 金大漢無期徒刑定讞，於 **2004 年 8 月 31 日** 在晉州監獄醫院因腦中風併發症病故。涉失職的地鐵司機與行控人員亦被判處業務過失致死罪。
* **制度改革：** 促使韓國全面更換全國地鐵車廂為不燃材料，並強制加裝月台排煙與緊急手動開門裝置。
""",
        "docs/亞洲/日本/1998-07-25-和歌山毒咖喱事件.md": """# 【日本】和歌山毒咖喱事件

> **檔案類型：** 刑事犯罪（無差別投毒） ｜ **發生日期：** 1998-07-25 ｜ **目前狀態：** 死刑定讞（尚未執行）

## 1. 核心主體與背景
* **涉案人：** 林真須美（時年 37 歲，前保險業務員）
* **家庭與犯罪背景：** 與丈夫林健治居住於和歌山市園部地區，夫妻倆長期透過為家人與熟人投保高額壽險與傷害險，並在食物中摻入微量毒物製造中毒假象以詐領巨額保險金。

## 2. 犯案動機 ／ 致災主因
* **犯案動機：** 司法認定其因在社區祭典準備過程中遭到鄰里冷落與摩擦，心生憤恨而將家中存放的劇毒「亞砷酸（砒霜）」投入祭典大鍋咖喱中。林真須美本人自始至終否認犯行。

## 3. 完整事件時間線
* **1998-07-25：** 和歌山市園部地區舉辦夏季祭典，食用大鍋咖喱的居民陸續出現劇烈嘔吐與休克，共 **67 人急性砷中毒、4 人死亡**（含兩名兒童）。
* **1998-10-04：** 警方先以保險詐欺及殺人未遂罪名逮捕林真須美夫婦，隨後在其家中搜出與咖喱中成分高度吻合的亞砷酸。
* **2002-12-11：** 和歌山地方法院一審判處死刑。
* **2009-04-21：** 日本最高法院駁回上訴，死刑定讞。

## 4. 判案結果 ／ 傷亡與制度檢討
* **司法結果與現況：** 死刑定讞，目前仍羈押於大阪拘置所，**尚未執行死刑**。辯護律師團持續以鑑定科學爭議為由提出再審聲請。
""",
        "docs/亞洲/台灣/2021-04-02-台鐵太魯閣號出軌事故.md": """# 【台灣】台鐵 408 次太魯閣號出軌事故

> **檔案類型：** 交通與工安災難 ｜ **發生日期：** 2021-04-02 ｜ **目前狀態：** 司法審判與制度改革中

## 1. 核心主體與背景
* **涉事單位與關鍵人：** 臺灣鐵路管理局、義祥工業社負責人李義祥、移工華文好。
* **事發前兆與隱患：** 清水隧道北口上方正進行鐵路行車安全改善工程，工地邊坡未依規定設置堅固防護圍籬，且施工廠商違規於清明連假期間私自施工。

## 2. 犯案動機 ／ 致災主因
* **事故直接原因：** 李義祥駕駛吊卡大貨車載運廢輪胎進入工地，轉彎時車輛卡在邊坡樹叢熄火，試圖用怪手違規拉扯脫困卻導致吊帶斷裂，吊卡車直接滑落至下方東正線軌道上。隨後高速駛來的 408 次太魯閣號煞車不及迎面撞上並出軌撞擊隧道壁。

## 3. 完整事件時間線
* **2021-04-02 09:28：** 太魯閣號於花蓮秀林鄉清水隧道北口撞擊滑落軌道的工程車，第 8 節車廂首當其衝削毀，全事故造成 **49 人罹難、213 人輕重傷**，為台鐵近半世紀最嚴重事故。
* **2022-11-11：** 花蓮地方法院一審依過失致死等罪判處李義祥有期徒刑 7 年 10 月。

## 4. 判案結果 ／ 傷亡與制度檢討
* **司法究責與改革：** 案件進入二審與後續司法程序；事故直接推動「國營臺灣鐵路股份有限公司」公司化改制，並全面建置鐵路沿線邊坡異物入侵自動預警系統。
"""
    }
    for path, content in samples.items():
        if not os.path.exists(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)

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
                        print(f"✅ 已歸檔：{fpath}")
            except Exception as e:
                print(f"AI 解析略過：{e}")
            time.sleep(5)

if __name__ == "__main__":
    run()
