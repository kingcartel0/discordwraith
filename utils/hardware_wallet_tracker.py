"""
Hardware Wallet Updates Tracker - Compact Integration
Fetches latest updates from Trezor and Ledger websites for city monitor display
"""

import aiohttp
import asyncio
import re
from typing import Dict, List, Optional
from datetime import datetime
import trafilatura
import logging

logger = logging.getLogger(__name__)

class HardwareWalletTracker:
    """Compact hardware wallet update tracker for Trezor and Ledger"""
    
    def __init__(self):
        self.session = None
        self.last_updates_cache = {}
        self.cache_duration = 300  # 5 minutes cache
        
    async def get_session(self):
        """Get or create aiohttp session"""
        if not self.session:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=10),
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                }
            )
        return self.session
    
    async def get_trezor_updates(self) -> Dict[str, str]:
        """Get compact Trezor Suite and Safe 5 updates"""
        try:
            session = await self.get_session()
            
            # Check cache first
            cache_key = "trezor_updates"
            if self._is_cached_valid(cache_key):
                return self.last_updates_cache[cache_key]["data"]
            
            # Fetch Trezor Suite updates
            suite_update = await self._fetch_trezor_suite_update(session)
            safe5_update = await self._fetch_trezor_safe5_update(session)
            
            updates = {
                "suite": suite_update or "No recent updates",
                "safe5": safe5_update or "No recent updates"
            }
            
            # Cache results
            self.last_updates_cache[cache_key] = {
                "data": updates,
                "timestamp": datetime.now().timestamp()
            }
            
            return updates
            
        except Exception as e:
            logger.error(f"Error fetching Trezor updates: {e}")
            return {"suite": "Update fetch failed", "safe5": "Update fetch failed"}
    
    async def get_ledger_updates(self) -> Dict[str, str]:
        """Get compact Ledger and Stax updates"""
        try:
            session = await self.get_session()
            
            # Check cache first
            cache_key = "ledger_updates"
            if self._is_cached_valid(cache_key):
                return self.last_updates_cache[cache_key]["data"]
            
            # Fetch Ledger updates
            ledger_update = await self._fetch_ledger_update(session)
            stax_update = await self._fetch_ledger_stax_update(session)
            
            updates = {
                "ledger": ledger_update or "No recent updates",
                "stax": stax_update or "No recent updates"
            }
            
            # Cache results
            self.last_updates_cache[cache_key] = {
                "data": updates,
                "timestamp": datetime.now().timestamp()
            }
            
            return updates
            
        except Exception as e:
            logger.error(f"Error fetching Ledger updates: {e}")
            return {"ledger": "Update fetch failed", "stax": "Update fetch failed"}
    
    async def _fetch_trezor_suite_update(self, session) -> Optional[str]:
        """Fetch latest Trezor Suite update"""
        try:
            # Try Trezor Suite releases page
            async with session.get("https://suite.trezor.io/web/static/") as response:
                if response.status == 200:
                    text = await response.text()
                    # Extract version from web app
                    version_match = re.search(r'version["\']?\s*:\s*["\']([^"\']+)', text)
                    if version_match:
                        return f"Suite v{version_match.group(1)}"
            
            # Fallback to GitHub releases
            async with session.get("https://api.github.com/repos/trezor/trezor-suite/releases/latest") as response:
                if response.status == 200:
                    data = await response.json()
                    tag = data.get("tag_name", "").replace("v", "")
                    date = data.get("published_at", "")[:10]  # YYYY-MM-DD
                    return f"Suite v{tag} ({date})"
                    
        except Exception as e:
            logger.debug(f"Trezor Suite fetch error: {e}")
        
        return None
    
    async def _fetch_trezor_safe5_update(self, session) -> Optional[str]:
        """Fetch latest Trezor Safe 5 update"""
        try:
            # Try Trezor firmware updates page
            async with session.get("https://trezor.io/learn/a/trezor-safe-5-firmware-updates") as response:
                if response.status == 200:
                    html = await response.text()
                    text_content = trafilatura.extract(html) or ""
                    
                    # Look for version mentions in firmware content
                    version_matches = re.findall(r'(?:firmware|version)\s*(\d+\.\d+\.\d+)', text_content, re.IGNORECASE)
                    if version_matches:
                        latest_version = max(version_matches, key=lambda x: tuple(map(int, x.split('.'))))
                        return f"Safe 5 FW v{latest_version}"
            
            # Fallback to general news
            async with session.get("https://trezor.io/learn") as response:
                if response.status == 200:
                    html = await response.text()
                    if "safe 5" in html.lower():
                        return "Safe 5 updates available"
                        
        except Exception as e:
            logger.debug(f"Trezor Safe 5 fetch error: {e}")
        
        return None
    
    async def _fetch_ledger_update(self, session) -> Optional[str]:
        """Fetch latest Ledger update"""
        try:
            # Try Ledger Live releases
            async with session.get("https://api.github.com/repos/LedgerHQ/ledger-live/releases/latest") as response:
                if response.status == 200:
                    data = await response.json()
                    tag = data.get("tag_name", "").replace("v", "")
                    date = data.get("published_at", "")[:10]
                    return f"Live v{tag} ({date})"
            
            # Fallback to website news
            async with session.get("https://www.ledger.com/blog") as response:
                if response.status == 200:
                    html = await response.text()
                    text_content = trafilatura.extract(html) or ""
                    
                    # Look for recent updates
                    if "ledger live" in text_content.lower():
                        return "Ledger Live updates available"
                        
        except Exception as e:
            logger.debug(f"Ledger fetch error: {e}")
        
        return None
    
    async def _fetch_ledger_stax_update(self, session) -> Optional[str]:
        """Fetch latest Ledger Stax update"""
        try:
            # Try Ledger Stax firmware page
            async with session.get("https://www.ledger.com/stax") as response:
                if response.status == 200:
                    html = await response.text()
                    text_content = trafilatura.extract(html) or ""
                    
                    # Look for firmware version mentions
                    version_matches = re.findall(r'(?:firmware|version)\s*(\d+\.\d+\.\d+)', text_content, re.IGNORECASE)
                    if version_matches:
                        latest_version = max(version_matches, key=lambda x: tuple(map(int, x.split('.'))))
                        return f"Stax FW v{latest_version}"
            
            # Check for Stax mentions in general updates
            async with session.get("https://www.ledger.com/blog/category/product-updates") as response:
                if response.status == 200:
                    html = await response.text()
                    if "stax" in html.lower():
                        return "Stax updates available"
                        
        except Exception as e:
            logger.debug(f"Ledger Stax fetch error: {e}")
        
        return None
    
    def _is_cached_valid(self, cache_key: str) -> bool:
        """Check if cached data is still valid"""
        if cache_key not in self.last_updates_cache:
            return False
        
        cached_time = self.last_updates_cache[cache_key]["timestamp"]
        current_time = datetime.now().timestamp()
        
        return (current_time - cached_time) < self.cache_duration
    
    async def get_compact_hardware_updates(self) -> str:
        """Get compact hardware wallet updates for city monitor"""
        try:
            # Fetch both Trezor and Ledger updates concurrently
            trezor_updates, ledger_updates = await asyncio.gather(
                self.get_trezor_updates(),
                self.get_ledger_updates(),
                return_exceptions=True
            )
            
            # Handle exceptions
            if isinstance(trezor_updates, Exception):
                trezor_updates = {"suite": "Fetch failed", "safe5": "Fetch failed"}
            if isinstance(ledger_updates, Exception):
                ledger_updates = {"ledger": "Fetch failed", "stax": "Fetch failed"}
            
            # Format compact display
            compact_text = (
                f"🔐 **Hardware Wallets**\n"
                f"📱 Trezor: {trezor_updates['suite']}\n"
                f"🛡️ Safe 5: {trezor_updates['safe5']}\n"
                f"💼 Ledger: {ledger_updates['ledger']}\n"
                f"📟 Stax: {ledger_updates['stax']}"
            )
            
            return compact_text
            
        except Exception as e:
            logger.error(f"Error getting compact hardware updates: {e}")
            return "🔐 **Hardware Wallets**\n❌ Updates unavailable"
    
    async def close(self):
        """Close the aiohttp session"""
        if self.session:
            await self.session.close()
            self.session = None

# Global instance
hardware_wallet_tracker = HardwareWalletTracker()