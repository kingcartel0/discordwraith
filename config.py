import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Configuration class for the Star Citizen verification bot"""
    
    def __init__(self):
        # Discord configuration
        self.DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN", "")
        self.DISCORD_CLIENT_ID = os.getenv("DISCORD_CLIENT_ID", "")
        
        # Star Citizen configuration
        self.SC_ORGANIZATION = os.getenv("SC_ORGANIZATION", "TEST")
        self.VERIFIED_ROLE_NAME = os.getenv("VERIFIED_ROLE_NAME", "Verified")
        
        # RSI website configuration
        self.RSI_BASE_URL = "https://robertsspaceindustries.com"
        self.ORG_MEMBERS_PATH = "/orgs/{org_sid}/members"
        
        # Request configuration
        self.REQUEST_TIMEOUT = 30
        self.MAX_RETRIES = 3
        self.RETRY_DELAY = 2
        
        # Database configuration
        self.DB_FILE = os.getenv("DB_FILE", "verified_users.db")
        
        # Headers for web scraping
        self.HEADERS = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }
    
    def get_org_members_url(self, org_sid: str) -> str:
        """Get the URL for organization members page"""
        return f"{self.RSI_BASE_URL}{self.ORG_MEMBERS_PATH.format(org_sid=org_sid)}"
    
    def get_org_search_url(self, org_name: str) -> str:
        """Get the URL for searching organizations"""
        return f"{self.RSI_BASE_URL}/community/orgs/listing?search={org_name}"
