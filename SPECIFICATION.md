# PTT 關鍵字監控系統規格書

## 1. 系統概述
本專案為一個自動化監控 PTT 指定看板的程式，能根據使用者設定的「關鍵字」與「時間範圍（例如 72 小時內）」進行篩選，並將符合條件的文章透過 Telegram、Microsoft Teams 或 Email 進行通知。系統具備防重複發送機制，確保同一篇文章不會被重複通知。

## 2. 系統架構

### 2.1 核心模組
*   **設定管理 (Configuration)**: 使用 `config.yaml` 統一管理系統參數，包含目標看板、關鍵字清單、監控頻率、時間過濾條件（如 N 小時內）、Telegram Bot Token/Chat ID、Teams Webhook URL 及 Email SMTP 設定。
*   **爬蟲抓取 (Fetcher)**: 負責發送 HTTP 請求至 PTT 網頁版，處理滿 18 歲 Cookie 驗證，獲取看板文章列表。
*   **資料解析 (Parser)**: 使用 BeautifulSoup 解析 HTML，提取文章標題、連結、作者及發布時間。
*   **過濾器 (Filter)**:
    *   **時間過濾 (Time Filter)**: 計算文章發布時間與當前時間的差值，排除超過設定時效（如 > 72 小時）的文章。
    *   **關鍵字過濾 (Keyword Filter)**: 比對文章標題是否包含設定的關鍵字。
*   **資料庫管理 (SQLite Manager)**: 
    *   使用輕量級 SQLite 資料庫 (`ptt_monitor.db`) 記錄已發送通知的文章 ID（文章連結的 Hash 或 PTT 原始 ID）。
    *   提供查詢功能，確保即將發送的文章尚未存在於資料庫中。
    *   在成功發送通知後，將文章記錄寫入資料庫。
*   **通知模組 (Notifier)**:
    *   **Telegram Bot**: (推薦個人用戶) 使用 Telegram Bot API 發送 Markdown 格式訊息。
    *   **Microsoft Teams**: 使用 Teams Incoming Webhook 發送結構化訊息。
    *   **Email**: 作為備援或替代方案，透過 SMTP 協定寄發郵件通知。
*   **排程系統 (Scheduler)**: 控制系統執行的週期，依照設定檔中的時間間隔（如每 10 分鐘）重複執行主程式。

## 3. 工作流程 (Workflow)

1. **啟動**: 系統讀取 `config.yaml` 載入設定參數。
2. **排程觸發**: 依照設定頻率觸發抓取任務。
3. **資料抓取與解析**: 獲取目標看板文章列表並解析出結構化資料。
4. **條件過濾**: 
   * 排除非設定時間範圍內的文章。
   * 排除標題未包含關鍵字的文章。
5. **去重檢查**: 針對符合條件的文章，查詢 SQLite 資料庫。若該文章 ID 已存在，則忽略。
6. **發送通知**: 呼叫 Notifier 模組，優先透過 Telegram 發送；若未設定或失敗，則嘗試 Teams；最後嘗試 Email。
7. **更新記錄**: 通知發送成功後，將該文章 ID 與發送時間寫入 SQLite 資料庫。

## 4. 技術選型建議
*   **程式語言**: Python 3.x
*   **核心套件**:
    *   網路請求: `requests`
    *   HTML 解析: `beautifulsoup4`
    *   排程任務: `schedule`
    *   資料庫: 內建 `sqlite3`
    *   設定檔解析: `pyyaml`
    *   時間處理: 內建 `datetime`

## 5. 待確認與準備事項
*   **Telegram Bot Token**: 需透過 Telegram `@BotFather` 建立機器人並取得 Token。
*   **Telegram Chat ID**: 需取得您個人的 Chat ID 或頻道 ID。
*   **Teams Webhook URL**: 需在指定的 Teams 頻道設定 Incoming Webhook，並取得呼叫網址。
*   **Email SMTP 帳密**: 若需使用 Email 通知，需準備寄件伺服器資訊（如 Gmail 需申請應用程式密碼）。

## 6. 專案檔案結構
*   `main.py`: 主程式入口，負責初始化、執行排程任務與流程控管。
*   `scraper.py`: 爬蟲邏輯，包含網頁抓取、標題過濾與精確時間驗證。
*   `database.py`: 資料庫操作，負責 SQLite 的初始化及文章去重檢查。
*   `notifier.py`: 通知發送邏輯，支援 Telegram, Teams Webhook 與 SMTP Email。
*   `config.yaml`: 使用者設定檔。
*   `requirements.txt`: Python 依賴套件清單。
*   `ptt_monitor.db`: (自動產生) 用於去重的 SQLite 資料庫檔案。
*   `ptt_monitor.log`: (自動產生) 系統執行日誌。

## 7. 如何開始使用

### 步驟 1: 安裝必要套件
在終端機切換至專案目錄。若您的系統提示 `pip: command not found`，請使用 `pip3` 或 `python3 -m pip`：
```bash
# 優先嘗試
pip3 install -r requirements.txt

# 若上述失敗，請嘗試
python3 -m pip install -r requirements.txt
```

### 步驟 2: 設定系統參數
編輯 `config.yaml` 檔案，根據需求調整以下內容：
*   **target**: 
    *   `boards`: 要掃描的看板清單。
    *   `keywords`: 追蹤的關鍵字清單。
    *   `time_range_hours`: 只抓取最近 N 小時內發布的文章。
*   **notifications**:
    *   `telegram`:
        *   `enabled`: 設為 `true`。
        *   `bot_token`: 貼上您的 Telegram Bot Token。
        *   `chat_id`: 貼上您的 Chat ID。
    *   `teams_webhook_url`: 貼上您的 Microsoft Teams Incoming Webhook 網址。
    *   `email`: 若需啟用 Email，將 `enabled` 設為 `true` 並填寫 SMTP 伺服器與帳密。

### 步驟 3: 執行程式
執行主程式開始監控（請統一使用 `python3`）：
```bash
python3 main.py
```
*   程式啟動後會先進行第一次掃描。
*   隨後會進入排程模式，依照 `check_interval_minutes` 設定的頻率自動執行。
*   若要停止程式，請按下 `Ctrl + C`。

### 步驟 4: 查看日誌
若想確認程式執行狀況，可查看 `ptt_monitor.log` 或觀察終端機輸出。

### 常見問題排除
*   **zsh: command not found: pip**:
    macOS 預設可能只提供 `pip3`。請改用 `pip3` 指令，或使用 `python3 -m pip`。
*   **如何取得 Telegram Bot Token & Chat ID**:
    1. 在 Telegram 搜尋 `@BotFather` 並輸入 `/newbot` 依照指示建立機器人。
    2. 建立後取得 `API TOKEN`。
    3. 搜尋 `@userinfobot` 並發送隨便一則訊息，即可取得您的 `Id` (即為 `chat_id`)。
    4. **重要**：必須先跟您的機器人開啟對話 (點擊 Start)，它才能發送訊息給您。
