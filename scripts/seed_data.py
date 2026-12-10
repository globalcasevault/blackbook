import os

SEVEN_CONTINENTS = {
    "亞洲": "收錄台灣、日本、韓國、中國、印度、東南亞等亞洲各國之重大刑事案件、懸案與世紀災難檔案。",
    "歐洲": "收錄英國、法國、德國、烏克蘭、俄羅斯等歐洲各國之重大刑事案件、恐怖攻擊與歷史災難檔案。",
    "北美洲": "收錄美國、加拿大、墨西哥等北美洲地區之連環重案、重大槍擊、恐攻與工安災難檔案。",
    "南美洲": "收錄巴西、阿根廷、智利等南美洲地區之重大刑事案件與天災事故檔案。",
    "非洲": "收錄盧安達、埃及、南非等非洲地區之重大歷史悲劇、治安事件與天然災害檔案。",
    "大洋洲": "收錄澳洲、紐西蘭等大洋洲地區之重大刑事重案與極端氣候災難檔案。",
    "南極洲": "收錄南極大陸極地探險、科研站意外與航空失事等特殊歷史檔案。",
}

def seed_initial_cases():
    for continent, desc in SEVEN_CONTINENTS.items():
        c_dir = os.path.join("docs", continent)
        os.makedirs(c_dir, exist_ok=True)
        index_path = os.path.join(c_dir, "index.md")

        country_sections = []
        for country in sorted(os.listdir(c_dir)):
            country_dir = os.path.join(c_dir, country)
            if os.path.isdir(country_dir):
                files = sorted([f for f in os.listdir(country_dir) if f.endswith(".md") and f != "index.md"], reverse=True)
                if files:
                    country_sections.append(f"### 📁 {country}（共 {len(files)} 份卷宗）")
                    for fname in files:
                        title = fname[:-3]
                        country_sections.append(f"* [{title}](/{continent}/{country}/{title})")
                    country_sections.append("")

        archive_list = "\n".join(country_sections) if country_sections else "> **目前狀態：** 本洲檔案庫已建立，系統每日自動掃描全球新聞並持續歸檔中。"
        md = f"# {continent} // 區域機密檔案櫃\n\n{desc}\n\n---\n\n## 已歸檔國家與卷宗目錄\n\n{archive_list}\n\n---\n\n[<< 返回七大洲總覽](/continents) ｜ [<< 返回檔案庫首頁](/)\n"
        with open(index_path, "w", encoding="utf-8") as f:
            f.write(md)

if __name__ == "__main__":
    seed_initial_cases()
