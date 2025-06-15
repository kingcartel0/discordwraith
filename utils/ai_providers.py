"""
Multi-provider AI API system for AQW search with fallback support
Supports OpenAI, Anthropic Claude, Groq, and Together AI
"""

import os
import json
import logging
import asyncio
import aiohttp
from typing import Dict, Optional, List
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)

class AIProvider(ABC):
    """Abstract base class for AI providers"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.name = self.__class__.__name__
        self._available = True
        
    @abstractmethod
    async def extract_item_data(self, html_content: str, item_name: str, item_url: str) -> Optional[Dict]:
        """Extract structured item data from HTML content"""
        pass
    
    def is_available(self) -> bool:
        """Check if this provider is available"""
        return self._available and bool(self.api_key)
    
    def disable(self, reason: str = ""):
        """Disable this provider"""
        self._available = False
        logger.warning(f"{self.name} disabled: {reason}")

class OpenAIProvider(AIProvider):
    """OpenAI API provider"""
    
    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.base_url = "https://api.openai.com/v1"
        
    async def extract_item_data(self, html_content: str, item_name: str, item_url: str) -> Optional[Dict]:
        if not self.is_available():
            return None
            
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": "gpt-4o",
                "messages": [
                    {
                        "role": "system",
                        "content": """Extract AQW item data from HTML and return JSON with these fields:
                        name, description, location, price, sellback, rarity, type, special_notes, images (array), stats (object)"""
                    },
                    {
                        "role": "user",
                        "content": f"Extract data for '{item_name}' from: {html_content[:6000]}"
                    }
                ],
                "response_format": {"type": "json_object"},
                "max_tokens": 800
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(f"{self.base_url}/chat/completions", 
                                      headers=headers, json=payload) as response:
                    if response.status == 429:
                        self.disable("Quota exceeded")
                        return None
                    elif response.status != 200:
                        logger.error(f"OpenAI API error: {response.status}")
                        return None
                        
                    data = await response.json()
                    result = json.loads(data['choices'][0]['message']['content'])
                    result['url'] = item_url
                    return result
                    
        except Exception as e:
            logger.error(f"OpenAI extraction failed: {e}")
            if "quota" in str(e).lower():
                self.disable("Quota exceeded")
            return None

class ClaudeProvider(AIProvider):
    """Anthropic Claude API provider"""
    
    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.base_url = "https://api.anthropic.com/v1"
        
    async def extract_item_data(self, html_content: str, item_name: str, item_url: str) -> Optional[Dict]:
        if not self.is_available():
            return None
            
        try:
            headers = {
                "x-api-key": self.api_key,
                "Content-Type": "application/json",
                "anthropic-version": "2023-06-01"
            }
            
            payload = {
                "model": "claude-3-haiku-20240307",
                "max_tokens": 800,
                "messages": [
                    {
                        "role": "user",
                        "content": f"""Extract AQW item data from this HTML and return only valid JSON:
                        
Item: {item_name}
HTML: {html_content[:6000]}

Return JSON with: name, description, location, price, sellback, rarity, type, special_notes, images (array), stats (object)"""
                    }
                ]
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(f"{self.base_url}/messages", 
                                      headers=headers, json=payload) as response:
                    if response.status == 429:
                        self.disable("Rate limited")
                        return None
                    elif response.status != 200:
                        logger.error(f"Claude API error: {response.status}")
                        return None
                        
                    data = await response.json()
                    content = data['content'][0]['text'].strip()
                    
                    # Extract JSON from response
                    if content.startswith('```json'):
                        content = content[7:-3]
                    elif content.startswith('{'):
                        pass
                    else:
                        # Find JSON in response
                        start = content.find('{')
                        end = content.rfind('}') + 1
                        if start >= 0 and end > start:
                            content = content[start:end]
                    
                    result = json.loads(content)
                    result['url'] = item_url
                    return result
                    
        except Exception as e:
            logger.error(f"Claude extraction failed: {e}")
            return None

class GroqProvider(AIProvider):
    """Groq API provider (fast inference)"""
    
    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.base_url = "https://api.groq.com/openai/v1"
        
    async def extract_item_data(self, html_content: str, item_name: str, item_url: str) -> Optional[Dict]:
        if not self.is_available():
            return None
            
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": "llama3-8b-8192",
                "messages": [
                    {
                        "role": "system",
                        "content": "Extract AQW item data from HTML. Return only valid JSON with: name, description, location, price, sellback, rarity, type, special_notes, images, stats"
                    },
                    {
                        "role": "user",
                        "content": f"Item: {item_name}\nHTML: {html_content[:5000]}"
                    }
                ],
                "max_tokens": 800,
                "temperature": 0.1
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(f"{self.base_url}/chat/completions", 
                                      headers=headers, json=payload) as response:
                    if response.status == 429:
                        self.disable("Rate limited")
                        return None
                    elif response.status != 200:
                        logger.error(f"Groq API error: {response.status}")
                        return None
                        
                    data = await response.json()
                    content = data['choices'][0]['message']['content']
                    
                    # Clean and parse JSON
                    if '```json' in content:
                        start = content.find('```json') + 7
                        end = content.find('```', start)
                        content = content[start:end].strip()
                    
                    result = json.loads(content)
                    result['url'] = item_url
                    return result
                    
        except Exception as e:
            logger.error(f"Groq extraction failed: {e}")
            return None

class TogetherProvider(AIProvider):
    """Together AI provider"""
    
    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.base_url = "https://api.together.xyz/v1"
        
    async def extract_item_data(self, html_content: str, item_name: str, item_url: str) -> Optional[Dict]:
        if not self.is_available():
            return None
            
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
                "messages": [
                    {
                        "role": "system",
                        "content": "Extract AQW item information from HTML. Return valid JSON only."
                    },
                    {
                        "role": "user",
                        "content": f"Extract data for AQW item '{item_name}' from HTML: {html_content[:5000]}\n\nReturn JSON with: name, description, location, price, sellback, rarity, type, special_notes, images, stats"
                    }
                ],
                "max_tokens": 800,
                "temperature": 0.1
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(f"{self.base_url}/chat/completions", 
                                      headers=headers, json=payload) as response:
                    if response.status == 429:
                        self.disable("Rate limited")
                        return None
                    elif response.status != 200:
                        logger.error(f"Together API error: {response.status}")
                        return None
                        
                    data = await response.json()
                    content = data['choices'][0]['message']['content']
                    
                    # Extract JSON from response
                    start = content.find('{')
                    end = content.rfind('}') + 1
                    if start >= 0 and end > start:
                        content = content[start:end]
                    
                    result = json.loads(content)
                    result['url'] = item_url
                    return result
                    
        except Exception as e:
            logger.error(f"Together extraction failed: {e}")
            return None

class MultiProviderAI:
    """Multi-provider AI system with automatic failover"""
    
    def __init__(self):
        self.providers: List[AIProvider] = []
        self._initialize_providers()
        
    def _initialize_providers(self):
        """Initialize all available AI providers"""
        # OpenAI
        openai_key = os.environ.get("OPENAI_API_KEY")
        if openai_key:
            self.providers.append(OpenAIProvider(openai_key))
            
        # Anthropic Claude
        claude_key = os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("CLAUDE_API_KEY")
        if claude_key:
            self.providers.append(ClaudeProvider(claude_key))
            
        # Groq
        groq_key = os.environ.get("GROQ_API_KEY")
        if groq_key:
            self.providers.append(GroqProvider(groq_key))
            
        # Together AI
        together_key = os.environ.get("TOGETHER_API_KEY")
        if together_key:
            self.providers.append(TogetherProvider(together_key))
            
        logger.info(f"Initialized {len(self.providers)} AI providers: {[p.name for p in self.providers]}")
    
    async def extract_item_data(self, html_content: str, item_name: str, item_url: str) -> Optional[Dict]:
        """Try each provider until one succeeds"""
        
        for provider in self.providers:
            if not provider.is_available():
                continue
                
            try:
                logger.debug(f"Trying {provider.name} for {item_name}")
                result = await provider.extract_item_data(html_content, item_name, item_url)
                
                if result:
                    # Validate result has required fields
                    required_fields = ['name', 'description', 'location', 'price', 'rarity', 'type', 'images']
                    if all(field in result for field in required_fields):
                        logger.info(f"Successfully extracted data using {provider.name}")
                        return result
                    else:
                        logger.warning(f"{provider.name} returned incomplete data")
                        
            except Exception as e:
                logger.error(f"{provider.name} failed: {e}")
                continue
        
        logger.warning(f"All AI providers failed for {item_name}")
        return None
    
    def get_available_providers(self) -> List[str]:
        """Get list of available provider names"""
        return [p.name for p in self.providers if p.is_available()]
    
    def has_available_providers(self) -> bool:
        """Check if any providers are available"""
        return any(p.is_available() for p in self.providers)

# Global instance
ai_system = MultiProviderAI()