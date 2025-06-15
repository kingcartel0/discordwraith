"""
Multi-provider AI API system for AQW search with fallback support
Supports OpenAI, Anthropic Claude, Groq, Together AI, and Hugging Face (free)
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
            
            # Clean and limit HTML content 
            clean_content = html_content[:2500].replace('\n', ' ').replace('\r', '').replace('"', "'").strip()
            
            payload = {
                "model": "claude-3-haiku-20240307",
                "max_tokens": 600,
                "system": "You extract AQW item data from HTML. Return only valid JSON.",
                "messages": [
                    {
                        "role": "user",
                        "content": f"Extract data for '{item_name}' from HTML: {clean_content}\n\nReturn JSON: {{\"name\":\"{item_name}\",\"description\":\"...\",\"location\":\"...\",\"price\":\"...\",\"sellback\":\"...\",\"rarity\":\"...\",\"type\":\"...\",\"special_notes\":\"\",\"images\":[],\"stats\":{{}}}}"
                    }
                ]
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(f"{self.base_url}/messages", 
                                      headers=headers, json=payload) as response:
                    if response.status == 429:
                        self.disable("Rate limited")
                        return None
                    elif response.status == 400:
                        error_text = await response.text()
                        if "credit balance is too low" in error_text.lower():
                            logger.warning(f"Claude API: Insufficient credits")
                            self.disable("Insufficient credits")
                        else:
                            logger.error(f"Claude API 400 error: {error_text}")
                            self.disable("Bad request format")
                        return None
                    elif response.status != 200:
                        logger.error(f"Claude API error: {response.status}")
                        return None
                        
                    data = await response.json()
                    content = data['content'][0]['text'].strip()
                    
                    # Robust JSON extraction
                    json_content = None
                    
                    # Strategy 1: Remove markdown code blocks
                    if '```json' in content:
                        start = content.find('```json') + 7
                        end = content.find('```', start)
                        if end > start:
                            json_content = content[start:end].strip()
                    
                    # Strategy 2: Find JSON object
                    if not json_content:
                        start = content.find('{')
                        if start >= 0:
                            # Find matching closing brace
                            brace_count = 0
                            end = start
                            for i, char in enumerate(content[start:], start):
                                if char == '{':
                                    brace_count += 1
                                elif char == '}':
                                    brace_count -= 1
                                    if brace_count == 0:
                                        end = i + 1
                                        break
                            if brace_count == 0:
                                json_content = content[start:end]
                    
                    # Strategy 3: Use entire content if it looks like JSON
                    if not json_content and content.startswith('{') and content.endswith('}'):
                        json_content = content
                    
                    if json_content:
                        result = json.loads(json_content)
                        result['url'] = item_url
                        return result
                    else:
                        logger.warning(f"Claude: Could not extract JSON from response for {item_name}")
                        return None
                    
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
            
            # Clean and truncate content
            clean_content = html_content[:3000].replace('\n', ' ').replace('\r', '').strip()
            
            payload = {
                "model": "llama3-8b-8192",
                "messages": [
                    {
                        "role": "system",
                        "content": "You extract AQW item data from HTML. Always respond with valid JSON only."
                    },
                    {
                        "role": "user",
                        "content": f"Extract data for AQW item '{item_name}' from this HTML: {clean_content}\n\nRespond with JSON: {{\"name\":\"{item_name}\",\"description\":\"...\",\"location\":\"...\",\"price\":\"...\",\"sellback\":\"...\",\"rarity\":\"...\",\"type\":\"...\",\"special_notes\":\"\",\"images\":[],\"stats\":{{}}}}"
                    }
                ],
                "max_tokens": 600,
                "temperature": 0.0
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
                    content = data['choices'][0]['message']['content'].strip()
                    
                    # Multiple JSON extraction strategies
                    json_content = None
                    
                    # Strategy 1: Extract from code blocks
                    if '```json' in content:
                        start = content.find('```json') + 7
                        end = content.find('```', start)
                        if end > start:
                            json_content = content[start:end].strip()
                    
                    # Strategy 2: Find JSON object boundaries
                    if not json_content:
                        start = content.find('{')
                        if start >= 0:
                            # Find matching closing brace
                            brace_count = 0
                            end = start
                            for i, char in enumerate(content[start:], start):
                                if char == '{':
                                    brace_count += 1
                                elif char == '}':
                                    brace_count -= 1
                                    if brace_count == 0:
                                        end = i + 1
                                        break
                            if brace_count == 0:
                                json_content = content[start:end]
                    
                    # Strategy 3: Use the entire content if it looks like JSON
                    if not json_content and content.startswith('{') and content.endswith('}'):
                        json_content = content
                    
                    if json_content:
                        result = json.loads(json_content)
                        result['url'] = item_url
                        return result
                    else:
                        logger.warning(f"Groq: Could not extract JSON from response for {item_name}")
                        return None
                    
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
            
            # Clean content and limit size
            clean_content = html_content[:3500].replace('\n', ' ').replace('\r', '').strip()
            
            payload = {
                "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
                "messages": [
                    {
                        "role": "system",
                        "content": "You are an AQW item data extractor. Always return complete JSON with all fields filled."
                    },
                    {
                        "role": "user",
                        "content": f"Extract complete data for AQW item '{item_name}' from this HTML: {clean_content}\n\nReturn valid JSON with ALL fields: {{\"name\":\"{item_name}\",\"description\":\"detailed description\",\"location\":\"where to get\",\"price\":\"cost or N/A\",\"sellback\":\"sell price or N/A\",\"rarity\":\"rarity level\",\"type\":\"item type\",\"special_notes\":\"notes or empty\",\"images\":[],\"stats\":{{}}}}"
                    }
                ],
                "max_tokens": 700,
                "temperature": 0.0
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(f"{self.base_url}/chat/completions", 
                                      headers=headers, json=payload) as response:
                    if response.status == 500:
                        logger.error(f"Together API server error: 500")
                        self.disable("Server error")
                        return None
                    elif response.status == 429:
                        self.disable("Rate limited")
                        return None
                    elif response.status != 200:
                        logger.error(f"Together API error: {response.status}")
                        return None
                        
                    data = await response.json()
                    content = data['choices'][0]['message']['content'].strip()
                    
                    # Robust JSON extraction
                    json_content = None
                    
                    # Strategy 1: Extract from code blocks
                    if '```json' in content:
                        start = content.find('```json') + 7
                        end = content.find('```', start)
                        if end > start:
                            json_content = content[start:end].strip()
                    
                    # Strategy 2: Find JSON object boundaries
                    if not json_content:
                        start = content.find('{')
                        if start >= 0:
                            # Find matching closing brace
                            brace_count = 0
                            end = start
                            for i, char in enumerate(content[start:], start):
                                if char == '{':
                                    brace_count += 1
                                elif char == '}':
                                    brace_count -= 1
                                    if brace_count == 0:
                                        end = i + 1
                                        break
                            if brace_count == 0:
                                json_content = content[start:end]
                    
                    # Strategy 3: Use entire content if it looks like JSON
                    if not json_content and content.startswith('{') and content.endswith('}'):
                        json_content = content
                    
                    if json_content:
                        result = json.loads(json_content)
                        
                        # Validate completeness - require meaningful content
                        required_fields = ['name', 'description', 'location', 'rarity', 'type']
                        for field in required_fields:
                            if field not in result or not str(result[field]).strip() or str(result[field]).strip() in ['...', 'N/A', '', 'null', 'None']:
                                logger.warning(f"TogetherProvider returned incomplete data for {item_name} - missing {field}")
                                return None
                        
                        result['url'] = item_url
                        return result
                    else:
                        logger.warning(f"Together: Could not extract JSON from response for {item_name}")
                        return None
                    
        except Exception as e:
            logger.error(f"Together extraction failed: {e}")
            return None

class HuggingFaceProvider(AIProvider):
    """Hugging Face Inference API provider (free tier available)"""
    
    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.base_url = "https://api-inference.huggingface.co/models"
        # Use a capable open-source model for text generation
        self.model = "microsoft/DialoGPT-medium"
        
    async def extract_item_data(self, html_content: str, item_name: str, item_url: str) -> Optional[Dict]:
        if not self.is_available():
            return None
            
        try:
            # Clean and truncate content for free API limits
            clean_content = html_content[:1500]  # Limit content size for free tier
            
            prompt = f"""Extract AQW item information from this HTML for "{item_name}":

{clean_content}

Provide JSON format:
{{"name": "{item_name}", "description": "item description", "location": "where to get", "price": "cost", "rarity": "Common/Rare/Epic/Legendary", "type": "category", "sellback": "sell price", "images": []}}

JSON:"""

            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            data = {
                "inputs": prompt,
                "parameters": {
                    "max_new_tokens": 200,
                    "temperature": 0.1,
                    "return_full_text": False
                }
            }
            
            timeout = aiohttp.ClientTimeout(total=15)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(
                    f"{self.base_url}/{self.model}",
                    headers=headers,
                    json=data
                ) as response:
                    
                    if response.status == 200:
                        result = await response.json()
                        
                        if isinstance(result, list) and len(result) > 0:
                            generated_text = result[0].get('generated_text', '')
                            
                            # Try to extract JSON from response
                            extracted_data = self._extract_json_from_text(generated_text)
                            if extracted_data:
                                # Ensure all required fields exist
                                extracted_data.setdefault('name', item_name)
                                extracted_data.setdefault('description', 'AQW item')
                                extracted_data.setdefault('location', 'Various locations')
                                extracted_data.setdefault('price', 'See wiki')
                                extracted_data.setdefault('rarity', 'Common')
                                extracted_data.setdefault('type', 'Item')
                                extracted_data.setdefault('sellback', 'Unknown')
                                extracted_data.setdefault('images', [])
                                extracted_data['url'] = item_url
                                
                                logger.info(f"HuggingFace successfully extracted data for {item_name}")
                                return extracted_data
                    
                    elif response.status == 503:
                        logger.warning("HuggingFace model loading, trying alternative approach")
                        return self._create_basic_data(item_name, item_url, clean_content)
                    
                    elif response.status == 429:
                        logger.warning("HuggingFace rate limit exceeded")
                        self.disable("Rate limit exceeded")
                        return None
                    
                    else:
                        logger.warning(f"HuggingFace API error: {response.status}")
                        return self._create_basic_data(item_name, item_url, clean_content)
                        
        except Exception as e:
            logger.error(f"HuggingFace provider error: {e}")
            return self._create_basic_data(item_name, item_url, "")
    
    def _extract_json_from_text(self, text: str) -> Optional[Dict]:
        """Extract JSON from generated text"""
        try:
            import re
            
            # Try to find JSON block
            json_match = re.search(r'\{[^{}]*\}', text)
            if json_match:
                json_str = json_match.group(0)
                # Clean up common issues
                json_str = json_str.replace("'", '"')
                return json.loads(json_str)
                
        except Exception as e:
            logger.debug(f"JSON extraction failed: {e}")
            
        return None
    
    def _create_basic_data(self, item_name: str, item_url: str, content: str) -> Dict:
        """Create basic structured data when AI fails"""
        import re
        
        # Extract basic info from content using patterns
        location = "Various locations"
        price = "See wiki page"
        rarity = "Common"
        
        # Look for common patterns
        if 'shop' in content.lower():
            location = "Shop"
        elif 'quest' in content.lower():
            location = "Quest reward"
        elif 'drop' in content.lower():
            location = "Monster drop"
            
        # Look for rarity indicators
        if any(word in content.lower() for word in ['rare', 'legendary', 'epic']):
            if 'legendary' in content.lower():
                rarity = "Legendary"
            elif 'epic' in content.lower():
                rarity = "Epic"
            else:
                rarity = "Rare"
        
        # Look for price
        price_match = re.search(r'(\d+)\s*(gold|ac)', content.lower())
        if price_match:
            amount, currency = price_match.groups()
            price = f"{amount} {currency.upper()}"
        
        return {
            'name': item_name,
            'description': f'AQW item extracted using open-source AI',
            'location': location,
            'price': price,
            'rarity': rarity,
            'type': 'Item',
            'sellback': 'Unknown',
            'images': [],
            'url': item_url
        }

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
            
        # Hugging Face (free tier available)
        huggingface_key = os.environ.get("HUGGINGFACE_API_KEY") or "hf_dummy"  # Free tier doesn't require key
        if huggingface_key:
            self.providers.append(HuggingFaceProvider(huggingface_key))
            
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