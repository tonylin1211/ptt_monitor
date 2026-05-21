import yaml
import schedule
import time
import sys
from loguru import logger
from database import DatabaseManager
from scraper import PTTScraper
from notifier import Notifier

def job(config):
    logger.info("開始執行 PTT 監控任務...")
    
    target_config = config.get("target", {})
    db_config = config.get("database", {})
    
    # 初始化模組
    db = DatabaseManager(db_config.get("path", "ptt_monitor.db"))
    scraper = PTTScraper(
        keywords=target_config.get("keywords", []),
        time_range_hours=target_config.get("time_range_hours", 12)
    )
    notifier = Notifier(config)
    
    # 遍歷看板
    for board in target_config.get("boards", []):
        logger.info(f"正在掃描看板: {board}")
        
        # 1. 抓取列表
        articles = scraper.get_articles(board)
        
        # 2. 過濾已發送的文章
        new_articles = [a for a in articles if not db.is_already_sent(a["id"])]
        
        if not new_articles:
            logger.info(f"看板 {board} 沒有新的關鍵字文章。")
            continue
            
        # 3. 驗證剩餘文章的時間
        filtered_articles = scraper.filter_articles(new_articles)
        
        # 4. 發送通知並記錄
        for art in filtered_articles:
            if notifier.notify(art):
                db.mark_as_sent(art["id"], art["board"], art["title"])
                logger.info(f"成功處理文章: {art['title']}")

def main():
    # 載入設定
    try:
        with open("config.yaml", "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
    except Exception as e:
        logger.error(f"無法載入 config.yaml: {e}")
        sys.exit(1)

    # 設定日誌
    logger.add("ptt_monitor.log", rotation="1 MB")
    
    # 執行第一次
    job(config)
    
    # 設定排程
    interval = config.get("target", {}).get("check_interval_minutes", 10)
    schedule.every(interval).minutes.do(job, config=config)
    
    logger.info(f"排程已啟動，每 {interval} 分鐘執行一次。按 Ctrl+C 結束。")
    
    while True:
        try:
            schedule.run_pending()
            time.sleep(1)
        except KeyboardInterrupt:
            logger.info("程式已手動終止。")
            break
        except Exception as e:
            logger.error(f"主迴圈發生異常: {e}")
            time.sleep(60)

if __name__ == "__main__":
    main()
