import requests
from bs4 import BeautifulSoup
import time
import random
from datetime import datetime, timedelta
from loguru import logger

class PTTScraper:
    BASE_URL = "https://www.ptt.cc"

    def __init__(self, keywords, time_range_hours):
        self.keywords = keywords
        self.time_range_hours = time_range_hours
        self.session = requests.Session()
        # 強化瀏覽器偽裝與連線設定
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
            "Accept-Language": "zh-TW,zh;q=0.9,en-US;q=0.8,en;q=0.7",
            "Referer": "https://www.ptt.cc/bbs/index.html",
            "Connection": "close"  # 請求完即建議關閉，避免佔用 PTT 連線數
        })
        # 處理 18 歲驗證 Cookie
        self.session.cookies.set("over18", "1")

    def get_articles(self, board):
        """抓取看板第一頁的文章清單 (強化重試機制)"""
        # 第一次查詢前先等待 3 秒，降低被 PTT Reset 的機率
        logger.info(f"準備掃描 {board}，先等待 3 秒以符合 PTT 友善規則...")
        time.sleep(3)
        
        url = f"{self.BASE_URL}/bbs/{board}/index.html"
        retries = 3
        for i in range(retries):
            try:
                # 增加逾時容忍度
                response = self.session.get(url, timeout=15)
                if response.status_code != 200:
                    logger.error(f"無法存取 {board}: {response.status_code}")
                    return []
                
                soup = BeautifulSoup(response.text, "html.parser")
                divs = soup.find_all("div", class_="r-ent")
                
                articles = []
                for div in divs:
                    title_div = div.find("div", class_="title")
                    if not title_div or not title_div.find("a"):
                        continue
                    
                    title = title_div.text.strip()
                    link = title_div.find("a")["href"]
                    article_id = link.split("/")[-1].replace(".html", "")
                    
                    if any(kw.lower() in title.lower() for kw in self.keywords):
                        articles.append({
                            "id": article_id,
                            "title": title,
                            "url": f"{self.BASE_URL}{link}",
                            "board": board
                        })
                
                return articles
            except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as e:
                wait_time = 5 * (i + 1) + random.uniform(1, 3)
                logger.warning(f"存取 {board} 失敗 (嘗試 {i+1}/{retries})，將於 {wait_time:.1f} 秒後重試... 錯誤: {e}")
                time.sleep(wait_time)
            except Exception as e:
                logger.error(f"抓取 {board} 列表時發生未預期錯誤: {e}")
                break
        return []

    def verify_time(self, article_url):
        """進入文章頁面確認發布時間 (增加保護延遲)"""
        retries = 2
        for i in range(retries):
            try:
                response = self.session.get(article_url, timeout=15)
                if response.status_code != 200:
                    return None
                
                soup = BeautifulSoup(response.text, "html.parser")
                meta_values = soup.find_all("span", class_="article-meta-value")
                
                if len(meta_values) < 4:
                    return None
                
                time_str = meta_values[3].text.strip()
                try:
                    publish_time = datetime.strptime(time_str, "%a %b %d %H:%M:%S %Y")
                    return publish_time
                except ValueError:
                    logger.warning(f"無法解析時間格式: {time_str}")
                    return None
            except Exception as e:
                wait_time = 3 * (i + 1)
                logger.warning(f"驗證時間失敗 (嘗試 {i+1}/{retries})，等待 {wait_time} 秒後重試: {e}")
                time.sleep(wait_time)
        return None

    def filter_articles(self, articles):
        """過濾出符合時間範圍的文章"""
        filtered = []
        now = datetime.now()
        threshold = now - timedelta(hours=self.time_range_hours)
        
        for art in articles:
            logger.info(f"正在驗證時間: {art['title']}")
            publish_time = self.verify_time(art["url"])
            
            if publish_time and publish_time >= threshold:
                art["publish_time"] = publish_time.strftime("%Y-%m-%d %H:%M:%S")
                filtered.append(art)
            
            # 顯著增加隨機延遲 2.0~5.0 秒，徹底降低 PTT 伺服器負擔
            time.sleep(random.uniform(2.0, 5.0))
            
        return filtered
