# Web_Scraping_in_Python_Selenium_Scrapy_ChatGPT_Prize_2024

用 Python 學網頁爬蟲的課程練習：BeautifulSoup、Selenium、Scrapy。

這是跟著線上課程「Web Scraping in Python Selenium Scrapy ChatGPT Prize 2024」（與本 repo 同名）邊學邊做，用來練習與驗證所學的 repo。

*English: My exercises from a Python web scraping course, organised by section: BeautifulSoup, XPath, Selenium 4, and Scrapy.*

## 這是什麼

內容依章節分成 `section_01` 到 `section_07`。

| 資料夾 | 內容 |
| --- | --- |
| `section_01` | 爬蟲速查表（PDF） |
| `section_02` | 用 `requests` 與 BeautifulSoup 抓一部電影的逐字稿，存成文字檔 |
| `section_03` | BeautifulSoup 抓多部電影，以及跟著分頁列抓多頁 |
| `section_04` | XPath 筆記（兩個練習用的連結） |
| `section_05` | Selenium 4 抓足球比賽資料表，操作按鈕與下拉選單，用 pandas 匯出 |
| `section_06` | Selenium 抓 Audible 的有聲書清單（前兩支抓搜尋頁，後兩支抓暢銷榜）：基本爬取、headless 模式、分頁、顯式等待 |
| `section_07` | Scrapy 專案，`worldometers` 爬蟲抓各國歷年人口 |

`chromedriver/` 放了 Selenium 用的 `chromedriver.exe` 與它的授權檔。

## 我學了什麼

2024 年 5 月到 6 月，照章節陸續上傳。從靜態頁面的 BeautifulSoup，到要操作瀏覽器的 Selenium（點擊、下拉選單、分頁、`WebDriverWait`），再到 Scrapy 的 spider、`response.follow` 與用 `meta` 在回呼之間傳資料。

## 技術

- Python
- `requests`、BeautifulSoup（`lxml` 解析器）
- Selenium 4、pandas
- Scrapy

## 怎麼執行

`requirements.txt` 是在 Windows 上 `pip freeze` 出來的清單，含 `pywin32` 這類只有 Windows 能裝的套件。

```
pip install -r requirements.txt
python section_03/3.bs4-multiple-pages.py
```

Scrapy 的爬蟲在 `section_07` 資料夾內執行：

```
cd section_07
scrapy crawl worldometers
```

這些腳本抓的是外部網站，網站改版後選擇器可能失效。
