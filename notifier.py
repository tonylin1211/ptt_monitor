import requests
import smtplib
from email.mime.text import MIMEText
from email.header import Header
from loguru import logger

class Notifier:
    def __init__(self, config):
        self.config = config
        self.tg_config = config.get("notifications", {}).get("telegram", {})
        self.teams_url = config.get("notifications", {}).get("teams_webhook_url")
        self.email_config = config.get("notifications", {}).get("email", {})

    def send_to_telegram(self, article):
        """發送訊息至 Telegram Bot"""
        if not self.tg_config.get("enabled") or not self.tg_config.get("bot_token"):
            return False
        
        token = self.tg_config.get("bot_token")
        chat_id = self.tg_config.get("chat_id")
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        
        message = (
            f"📢 *PTT 監控通知*\n"
            f"------------------\n"
            f"*看板*: {article['board']}\n"
            f"*標題*: {article['title']}\n"
            f"*時間*: {article['publish_time']}\n"
            f"[點擊查看文章]({article['url']})"
        )
        
        payload = {
            "chat_id": chat_id,
            "text": message,
            "parse_mode": "Markdown"
        }
        
        try:
            response = requests.post(url, json=payload)
            if response.status_code == 200:
                logger.info(f"Telegram 通知發送成功: {article['title']}")
                return True
            else:
                logger.error(f"Telegram 通知失敗: {response.status_code}, {response.text}")
                return False
        except Exception as e:
            logger.error(f"Telegram 通知發生異常: {e}")
            return False

    def send_to_teams(self, article):
        """發送訊息至 Microsoft Teams"""
        if not self.teams_url:
            return False
        
        payload = {
            "type": "message",
            "attachments": [{
                "contentType": "application/vnd.microsoft.card.adaptive",
                "content": {
                    "type": "AdaptiveCard",
                    "body": [
                        {"type": "TextBlock", "text": "發現符合關鍵字的文章！", "weight": "Bolder", "size": "Medium"},
                        {"type": "FactSet", "facts": [
                            {"title": "看板:", "value": article['board']},
                            {"title": "標題:", "value": article['title']},
                            {"title": "時間:", "value": article['publish_time']}
                        ]},
                        {"type": "ActionSet", "actions": [
                            {"type": "Action.OpenUrl", "title": "查看文章", "url": article['url']}
                        ]}
                    ],
                    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
                    "version": "1.0"
                }
            }]
        }
        
        try:
            # 注意: Teams Webhook 可能需要簡單格式，這裡先用基礎 Text 測試
            simple_payload = {
                "text": f"📢 **PTT 監控通知**\n\n**看板**: {article['board']}\n**標題**: {article['title']}\n**時間**: {article['publish_time']}\n[點擊查看文章]({article['url']})"
            }
            response = requests.post(self.teams_url, json=simple_payload)
            if response.status_code == 200:
                logger.info(f"Teams 通知發送成功: {article['title']}")
                return True
            else:
                logger.error(f"Teams 通知失敗: {response.status_code}, {response.text}")
                return False
        except Exception as e:
            logger.error(f"Teams 通知發生異常: {e}")
            return False

    def send_to_email(self, article):
        """發送訊息至 Email"""
        if not self.email_config.get("enabled"):
            return False
        
        msg_content = f"""
        發現符合條件文章:
        看板: {article['board']}
        標題: {article['title']}
        發布時間: {article['publish_time']}
        連結: {article['url']}
        """
        
        msg = MIMEText(msg_content, 'plain', 'utf-8')
        msg['Subject'] = Header(f"PTT 監控通知: {article['title']}", 'utf-8')
        msg['From'] = self.email_config.get("sender_email")
        msg['To'] = self.email_config.get("receiver_email")
        
        try:
            server = smtplib.SMTP(self.email_config.get("smtp_server"), self.email_config.get("smtp_port"))
            server.starttls()
            server.login(self.email_config.get("sender_email"), self.email_config.get("sender_password"))
            server.sendmail(self.email_config.get("sender_email"), [self.email_config.get("receiver_email")], msg.as_string())
            server.quit()
            logger.info(f"Email 通知發送成功: {article['title']}")
            return True
        except Exception as e:
            logger.error(f"Email 通知發生異常: {e}")
            return False

    def notify(self, article):
        """執行通知流程 (優先 Telegram, 其次 Teams, 最後 Email)"""
        success = False
        
        # 嘗試 Telegram
        if self.tg_config.get("enabled"):
            success = self.send_to_telegram(article)
            
        # 若 Telegram 未設定或失敗，嘗試 Teams
        if not success and self.teams_url:
            success = self.send_to_teams(article)
        
        # 若皆失敗且 Email 已啟用，嘗試 Email
        if not success and self.email_config.get("enabled"):
            success = self.send_to_email(article)
            
        return success
