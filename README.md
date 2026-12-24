# Web_Scraping_in_Python_Selenium_Scrapy_ChatGPT_Prize_2024

用 Python 學網頁爬蟲。這裡有兩種東西：一支我自己選題、自己寫的爬蟲，以及 2024 年跟著課程做的練習。

*English: A scraper of my own that charts how long each Linux kernel version was supported, plus my 2024 exercises from a web scraping course. The exercises follow the course, and [most of them no longer work](#2024-年的練習現在還能跑嗎).*

[作品頁 Work page](https://evilryo0309.github.io/work/linux-kernel-support/)

## 一個 Linux 核心能活多久？

[`linux_kernel_support`](linux_kernel_support) 讀維基百科的一頁，存下 Linux 3.0 以來每個版本的發布與停止支援日期，再畫成一張圖。一般版本的支援期，中位數是 3 個月，長期支援版最久的撐了 76 個月。

![每個 Linux 版本的支援年數。長期支援版多半有四到六年，最新的 6.18 目前只排了三年](linux_kernel_support/chart.png)

圖在 [`index.html`](linux_kernel_support/index.html)，下載整個 repo 後用瀏覽器打開就能看，不需要伺服器。

```
pip install -r linux_kernel_support/requirements.txt
python -m linux_kernel_support.scrape
python -m linux_kernel_support.page
python -m unittest discover -s linux_kernel_support -t .
```

第一行裝套件，第二行抓資料，第三行用存好的資料重畫網頁，最後一行跑測試。都在 repo 根目錄執行，需要 Python 3.10 以上。測試只讀存下來的網頁，不連外部網站。

### 怎麼抓才有禮貌

- 每次只送兩個請求：先讀 `robots.txt`，等至少 5 秒，再讀那一頁。`robots.txt` 不允許就停下來。
- 每個請求的 User-Agent 都寫明程式名稱和這個 repo 的網址，網站管理者有問題時找得到人。
- 只讀版本、日期和備註這幾欄。頁面上有維護者的名字，程式不讀也不存。
- 頁面改版、少了版本、日期讀不懂，或網站回了別的頁面，程式會印出 `FAILED` 和原因，結束代碼是 1，已存的資料不會動到。

### 資料來源

資料來自維基百科的 [Linux kernel version history](https://en.wikipedia.org/wiki/Linux_kernel_version_history)，讀取日期和當時的版本連結記在 [`source.json`](linux_kernel_support/data/source.json)。

- 使用條款：[Wikimedia Terms of Use](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use)
- 對爬蟲的規定：[robots.txt](https://en.wikipedia.org/robots.txt) 和 [Robot policy](https://wikitech.wikimedia.org/wiki/Robot_policy)
- 授權：[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。`data` 裡的資料和測試用的網頁也是這個授權。

網頁的字型是 Anybody、Noto Serif TC 和 Noto Sans TC，只留下網頁用到的字，授權檔放在 [`fonts`](linux_kernel_support/fonts)。

授權 Licence：只有 `linux_kernel_support/` 用 [MIT 授權](linux_kernel_support/LICENSE)，但不包含來自維基百科的 `data`、`tests/pages/version_history.html`，以及 `index.html` 和 `chart.png` 裡的資料（CC BY-SA 4.0），也不包含 `fonts` 的字型（OFL 1.1）。repo 的其他部分跟著課程做，沒有授權。*Only `linux_kernel_support/` is under the MIT licence. It leaves out what comes from Wikipedia (`data`, `tests/pages/version_history.html`, and the data shown in `index.html` and `chart.png`, all CC BY-SA 4.0) and the fonts in `fonts` (OFL 1.1). The rest of the repo follows a course and has no licence.*

## 2024 年的課程練習

`section_02` 到 `section_07` 是 2024 年 5 月到 6 月跟著線上課程「Web Scraping in Python Selenium Scrapy ChatGPT Prize 2024」做的，講師是 Frank Andrade。題目、網站和大部分程式碼都來自課程，不是我的設計。

| 資料夾 | 內容 |
| --- | --- |
| `section_02` | 用 `requests` 與 BeautifulSoup 抓一部電影的逐字稿 |
| `section_03` | BeautifulSoup 抓多部電影，以及跟著分頁列抓多頁 |
| `section_04` | XPath 筆記（兩個練習用的連結） |
| `section_05` | Selenium 4 抓足球比賽資料表，操作按鈕與下拉選單，用 pandas 匯出 |
| `section_06` | Selenium 抓 Audible 的有聲書清單：基本爬取、headless 模式、分頁、顯式等待 |
| `section_07` | Scrapy 專案，`worldometers` 爬蟲抓各國歷年人口 |

### 2024 年的練習現在還能跑嗎

2026-12-23 用 Python 3.12、Selenium 4.21.0 和 Scrapy 2.11.2 重跑了一次，只有一支還照原本的樣子運作。

| 程式 | 結果 | 原因 |
| --- | --- | --- |
| `section_02/section_02_10.py`<br>`section_03/2.bs4-multiple-movies.py`<br>`section_03/3.bs4-multiple-pages.py` | 當掉，`AttributeError` | 網站把請求轉到機器人檢查頁，找不到要的元素 |
| `section_05/1.selenium4-adamchoi.py` | 當掉，`NoSuchElementException` | 表格的列變了，有的列沒有第二格 |
| `section_05/2.selenium4-adamchoi-dropdown.py` | 跑完，存了 344 列，但**資料是錯的** | 表格多了一欄，主隊變成空白，比分欄裡是隊名 |
| `section_06/1.audible+-+building+the+spider.py` | 正常，存了 20 本書 | |
| `section_06/2.audible+-+headless+mode.py` | 沒有整支重跑，但 headless 設定沒有作用 | Selenium 4.21 不理會 `options.headless = True` |
| `section_06/3.audible+-+pagination.py`<br>`section_06/4.audible+-+waits.py` | 沒有重跑 | 網址會轉到 `/charts/best`，而 Audible 的 `robots.txt` 不允許帶參數的 `/charts/` 網址 |
| `section_07` 的 `worldometers` | 跑完，存了 0 筆 | `//td/a` 在新的頁面上找不到任何東西 |

最麻煩的是跑完卻給錯資料的那支，和跑完卻什麼都沒存的那支，因為兩支都沒有報錯。所以我自己的爬蟲會先檢查欄位名稱、版本有沒有缺號，再決定要不要存。

這些程式保留 2024 年的樣子，沒有修。要執行的話，先裝根目錄的 `requirements.txt`。它是在 Windows 上 `pip freeze` 出來的，含只有 Windows 能裝的套件。
