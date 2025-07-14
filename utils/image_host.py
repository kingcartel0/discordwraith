import os
import requests
import hashlib
import time
from typing import Optional, Dict, Any

class ImageHostManager:
    """Manages image hosting on external CDN services like bunny.net"""
    
    def __init__(self):
        # Configuration for bunny.net CDN
        self.bunny_storage_zone = os.environ.get('BUNNY_STORAGE_ZONE', '')
        self.bunny_api_key = os.environ.get('BUNNY_API_KEY', '')
        self.bunny_cdn_url = os.environ.get('BUNNY_CDN_URL', '')
        
        # Fallback configuration for other services
        self.fallback_host = os.environ.get('IMAGE_HOST_URL', '')
        self.fallback_api_key = os.environ.get('IMAGE_HOST_API_KEY', '')
        
        self.enabled = bool(self.bunny_storage_zone and self.bunny_api_key and self.bunny_cdn_url)
        
    def generate_filename(self, content: bytes, extension: str = 'gif') -> str:
        """Generate a unique filename based on content hash"""
        content_hash = hashlib.sha256(content).hexdigest()[:16]
        timestamp = int(time.time())
        return f"lootbox_{timestamp}_{content_hash}.{extension}"
    
    async def upload_to_bunny(self, content: bytes, filename: str) -> Optional[str]:
        """Upload content to bunny.net CDN"""
        if not self.enabled:
            return None
            
        try:
            # bunny.net storage API endpoint
            upload_url = f"https://storage.bunnycdn.com/{self.bunny_storage_zone}/lootbox/{filename}"
            
            headers = {
                'AccessKey': self.bunny_api_key,
                'Content-Type': 'application/octet-stream'
            }
            
            print(f"DEBUG: Uploading {len(content)} bytes to bunny.net as {filename}")
            
            response = requests.put(upload_url, data=content, headers=headers, timeout=30)
            
            if response.status_code == 201:
                # Successfully uploaded, return CDN URL
                cdn_url = f"{self.bunny_cdn_url}/lootbox/{filename}"
                print(f"DEBUG: Successfully uploaded to bunny.net: {cdn_url}")
                return cdn_url
            else:
                print(f"DEBUG: bunny.net upload failed: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            print(f"DEBUG: Error uploading to bunny.net: {e}")
            return None
    
    async def upload_to_fallback(self, content: bytes, filename: str) -> Optional[str]:
        """Upload to fallback image host (supports multiple services)"""
        if not self.fallback_host or not self.fallback_api_key:
            return None
            
        try:
            # Support for multiple fast image hosting services
            if 'imgur' in self.fallback_host.lower():
                return await self.upload_to_imgur(content, filename)
            elif 'catbox' in self.fallback_host.lower():
                return await self.upload_to_catbox(content, filename)
            elif 'imagehost' in self.fallback_host.lower():
                return await self.upload_to_imagehost(content, filename)
            else:
                # Generic image host API
                upload_url = f"{self.fallback_host}/upload"
                
                files = {'file': (filename, content, 'image/gif')}
                headers = {'Authorization': f'Bearer {self.fallback_api_key}'}
                
                print(f"DEBUG: Uploading {len(content)} bytes to generic fallback host")
                
                response = requests.post(upload_url, files=files, headers=headers, timeout=30)
                
                if response.status_code == 200:
                    result = response.json()
                    image_url = result.get('url')
                    print(f"DEBUG: Successfully uploaded to generic fallback host: {image_url}")
                    return image_url
                else:
                    print(f"DEBUG: Generic fallback upload failed: {response.status_code}")
                    return None
                
        except Exception as e:
            print(f"DEBUG: Error uploading to fallback host: {e}")
            return None
    
    async def upload_to_imgur(self, content: bytes, filename: str) -> Optional[str]:
        """Upload to Imgur API"""
        try:
            import base64
            
            # Imgur API endpoint
            upload_url = "https://api.imgur.com/3/image"
            
            # Convert to base64
            image_b64 = base64.b64encode(content).decode('utf-8')
            
            headers = {
                'Authorization': f'Client-ID {self.fallback_api_key}',
                'Content-Type': 'application/json'
            }
            
            data = {
                'image': image_b64,
                'type': 'base64',
                'name': filename
            }
            
            print(f"DEBUG: Uploading {len(content)} bytes to Imgur")
            
            response = requests.post(upload_url, json=data, headers=headers, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                if result.get('success'):
                    image_url = result['data']['link']
                    print(f"DEBUG: Successfully uploaded to Imgur: {image_url}")
                    return image_url
                else:
                    print(f"DEBUG: Imgur upload failed: {result.get('data', {}).get('error')}")
                    return None
            else:
                print(f"DEBUG: Imgur upload failed: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"DEBUG: Error uploading to Imgur: {e}")
            return None
    
    async def upload_to_catbox(self, content: bytes, filename: str) -> Optional[str]:
        """Upload to Catbox.moe (very fast, no API key required)"""
        try:
            upload_url = "https://catbox.moe/user/api.php"
            
            files = {
                'fileToUpload': (filename, content, 'image/gif'),
                'reqtype': (None, 'fileupload')
            }
            
            print(f"DEBUG: Uploading {len(content)} bytes to Catbox.moe")
            
            response = requests.post(upload_url, files=files, timeout=30)
            
            if response.status_code == 200:
                image_url = response.text.strip()
                if image_url.startswith('https://'):
                    print(f"DEBUG: Successfully uploaded to Catbox.moe: {image_url}")
                    return image_url
                else:
                    print(f"DEBUG: Catbox.moe upload failed: {image_url}")
                    return None
            else:
                print(f"DEBUG: Catbox.moe upload failed: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"DEBUG: Error uploading to Catbox.moe: {e}")
            return None
    
    async def upload_to_imagehost(self, content: bytes, filename: str) -> Optional[str]:
        """Upload to ImageHost.io (fast hosting service)"""
        try:
            upload_url = "https://api.imagehost.io/v1/upload"
            
            files = {'file': (filename, content, 'image/gif')}
            headers = {'Authorization': f'Bearer {self.fallback_api_key}'}
            
            print(f"DEBUG: Uploading {len(content)} bytes to ImageHost.io")
            
            response = requests.post(upload_url, files=files, headers=headers, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                if result.get('success'):
                    image_url = result['data']['url']
                    print(f"DEBUG: Successfully uploaded to ImageHost.io: {image_url}")
                    return image_url
                else:
                    print(f"DEBUG: ImageHost.io upload failed: {result.get('message')}")
                    return None
            else:
                print(f"DEBUG: ImageHost.io upload failed: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"DEBUG: Error uploading to ImageHost.io: {e}")
            return None
    
    async def upload_image(self, content: bytes, filename: str = None) -> Optional[str]:
        """Upload image to available hosting service with multiple fallbacks"""
        if not filename:
            filename = self.generate_filename(content)
            
        # Try bunny.net first (fastest if configured)
        if self.enabled:
            url = await self.upload_to_bunny(content, filename)
            if url:
                return url
        
        # Try configured fallback service
        if self.fallback_host and self.fallback_api_key:
            url = await self.upload_to_fallback(content, filename)
            if url:
                return url
        
        # Try Catbox.moe as final fallback (no API key required, very fast)
        print("DEBUG: Trying Catbox.moe as final fallback...")
        url = await self.upload_to_catbox(content, filename)
        if url:
            return url
            
        print("DEBUG: All image hosting services failed")
        return None
    
    async def upload_lootbox_animation(self, gif_content: bytes) -> Optional[str]:
        """Upload lootbox animation GIF to CDN"""
        filename = self.generate_filename(gif_content, 'gif')
        return await self.upload_image(gif_content, filename)
    
    def get_config_status(self) -> Dict[str, Any]:
        """Get configuration status for debugging"""
        return {
            'bunny_enabled': self.enabled,
            'bunny_storage_zone': bool(self.bunny_storage_zone),
            'bunny_api_key': bool(self.bunny_api_key),
            'bunny_cdn_url': bool(self.bunny_cdn_url),
            'fallback_host': bool(self.fallback_host),
            'fallback_api_key': bool(self.fallback_api_key)
        }