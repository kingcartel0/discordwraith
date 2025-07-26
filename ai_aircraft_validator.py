#!/usr/bin/env python3
"""
AI-Powered Aircraft Validation System
Uses multiple AI providers to validate and enhance aircraft detection accuracy
"""

import asyncio
import logging
import os
import json
import aiohttp
from typing import Dict, List, Optional, Any
from datetime import datetime
import openai
import anthropic

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AIAircraftValidator:
    """Multi-AI validation system for aircraft authenticity and classification"""
    
    def __init__(self):
        # AI API configurations
        self.openai_client = None
        self.anthropic_client = None
        self.together_api_key = os.getenv('TOGETHER_API_KEY')
        self.groq_api_key = os.getenv('GROQ_API_KEY')
        self.gemini_api_key = os.getenv('GEMINI_API_KEY')
        
        # Initialize AI clients
        self._init_ai_clients()
        
        # Validation cache
        self.validation_cache = {}
        self.cache_duration = 1800  # 30 minutes
        
    def _init_ai_clients(self):
        """Initialize AI client connections"""
        try:
            # OpenAI Client
            openai_key = os.getenv('OPENAI_API_KEY')
            if openai_key:
                self.openai_client = openai.OpenAI(api_key=openai_key)
                logger.info("OpenAI client initialized")
            
            # Anthropic Client
            anthropic_key = os.getenv('ANTHROPIC_API_KEY')
            if anthropic_key:
                self.anthropic_client = anthropic.Anthropic(api_key=anthropic_key)
                logger.info("Anthropic client initialized")
                
        except Exception as e:
            logger.warning(f"AI client initialization error: {e}")
    
    async def validate_aircraft_with_ai(self, aircraft_data: Dict, detection_source: str) -> Dict:
        """
        Use AI to validate aircraft authenticity and provide enhanced analysis
        """
        cache_key = f"{aircraft_data.get('icao24', '')}_{aircraft_data.get('callsign', '')}"
        
        # Check cache first
        if cache_key in self.validation_cache:
            cached = self.validation_cache[cache_key]
            if (datetime.now() - cached['timestamp']).seconds < self.cache_duration:
                return cached['result']
        
        # Prepare aircraft context for AI analysis
        aircraft_context = self._prepare_aircraft_context(aircraft_data, detection_source)
        
        # Run parallel AI validations
        validation_tasks = []
        
        if self.openai_client:
            validation_tasks.append(self._validate_with_openai(aircraft_context))
        
        if self.anthropic_client:
            validation_tasks.append(self._validate_with_anthropic(aircraft_context))
        
        if self.together_api_key:
            validation_tasks.append(self._validate_with_together(aircraft_context))
        
        if self.groq_api_key:
            validation_tasks.append(self._validate_with_groq(aircraft_context))
        
        if self.gemini_api_key:
            validation_tasks.append(self._validate_with_gemini(aircraft_context))
        
        # Execute all validations concurrently
        ai_results = []
        if validation_tasks:
            try:
                ai_results = await asyncio.gather(*validation_tasks, return_exceptions=True)
            except Exception as e:
                logger.error(f"AI validation error: {e}")
        
        # Aggregate AI responses
        validation_result = self._aggregate_ai_responses(ai_results, aircraft_data)
        
        # Cache result
        self.validation_cache[cache_key] = {
            'result': validation_result,
            'timestamp': datetime.now()
        }
        
        return validation_result
    
    def _prepare_aircraft_context(self, aircraft_data: Dict, detection_source: str) -> str:
        """Prepare context for AI analysis"""
        callsign = aircraft_data.get('callsign', 'UNKNOWN')
        icao24 = aircraft_data.get('icao24', 'UNKNOWN')
        altitude = aircraft_data.get('altitude', aircraft_data.get('alt_baro', 0))
        speed = aircraft_data.get('velocity', aircraft_data.get('gs', 0))
        lat = aircraft_data.get('lat', 0)
        lon = aircraft_data.get('lon', 0)
        
        context = f"""
Aircraft Detection Analysis Required:

BASIC DATA:
- Callsign: {callsign}
- ICAO24: {icao24}
- Source: {detection_source}
- Altitude: {altitude} ft
- Speed: {speed} kts
- Position: {lat}, {lon}

ANALYSIS REQUEST:
1. Is this callsign pattern consistent with authentic military aircraft?
2. Does the ICAO24 hex code match known military allocations?
3. Are the flight parameters (altitude, speed, location) realistic for military operations?
4. Any red flags suggesting this might be stale, test, or civilian data?
5. Confidence level (1-10) that this is a genuine real-time military aircraft?

Please provide concise analysis focusing on authenticity indicators.
"""
        return context
    
    async def _validate_with_openai(self, context: str) -> Dict:
        """Validate using OpenAI GPT-4"""
        try:
            response = await asyncio.to_thread(
                self.openai_client.chat.completions.create,
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are a military aviation expert analyzing aircraft detection data for authenticity. Provide concise, technical analysis."},
                    {"role": "user", "content": context}
                ],
                max_tokens=300,
                temperature=0.1
            )
            
            return {
                'provider': 'OpenAI GPT-4o',
                'analysis': response.choices[0].message.content,
                'success': True
            }
        except Exception as e:
            logger.error(f"OpenAI validation failed: {e}")
            return {'provider': 'OpenAI GPT-4o', 'success': False, 'error': str(e)}
    
    async def _validate_with_anthropic(self, context: str) -> Dict:
        """Validate using Anthropic Claude"""
        try:
            response = await asyncio.to_thread(
                self.anthropic_client.messages.create,
                model="claude-3-5-sonnet-20241022",
                max_tokens=300,
                temperature=0.1,
                messages=[
                    {"role": "user", "content": f"As a military aviation expert, analyze this aircraft detection for authenticity:\n\n{context}"}
                ]
            )
            
            return {
                'provider': 'Anthropic Claude',
                'analysis': response.content[0].text,
                'success': True
            }
        except Exception as e:
            logger.error(f"Anthropic validation failed: {e}")
            return {'provider': 'Anthropic Claude', 'success': False, 'error': str(e)}
    
    async def _validate_with_together(self, context: str) -> Dict:
        """Validate using Together AI"""
        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    'Authorization': f'Bearer {self.together_api_key}',
                    'Content-Type': 'application/json'
                }
                
                payload = {
                    'model': 'meta-llama/Llama-3-70b-chat-hf',
                    'messages': [
                        {'role': 'system', 'content': 'You are a military aviation expert analyzing aircraft data.'},
                        {'role': 'user', 'content': context}
                    ],
                    'max_tokens': 300,
                    'temperature': 0.1
                }
                
                async with session.post('https://api.together.xyz/v1/chat/completions', 
                                      headers=headers, json=payload) as response:
                    if response.status == 200:
                        data = await response.json()
                        return {
                            'provider': 'Together AI Llama-3',
                            'analysis': data['choices'][0]['message']['content'],
                            'success': True
                        }
                    else:
                        raise Exception(f"HTTP {response.status}")
        except Exception as e:
            logger.error(f"Together AI validation failed: {e}")
            return {'provider': 'Together AI', 'success': False, 'error': str(e)}
    
    async def _validate_with_groq(self, context: str) -> Dict:
        """Validate using Groq"""
        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    'Authorization': f'Bearer {self.groq_api_key}',
                    'Content-Type': 'application/json'
                }
                
                payload = {
                    'model': 'llama-3.1-70b-versatile',
                    'messages': [
                        {'role': 'system', 'content': 'You are a military aviation expert analyzing aircraft detection data.'},
                        {'role': 'user', 'content': context}
                    ],
                    'max_tokens': 300,
                    'temperature': 0.1
                }
                
                async with session.post('https://api.groq.com/openai/v1/chat/completions',
                                      headers=headers, json=payload) as response:
                    if response.status == 200:
                        data = await response.json()
                        return {
                            'provider': 'Groq Llama-3.1',
                            'analysis': data['choices'][0]['message']['content'],
                            'success': True
                        }
                    else:
                        raise Exception(f"HTTP {response.status}")
        except Exception as e:
            logger.error(f"Groq validation failed: {e}")
            return {'provider': 'Groq', 'success': False, 'error': str(e)}
    
    async def _validate_with_gemini(self, context: str) -> Dict:
        """Validate using Google Gemini"""
        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    'Content-Type': 'application/json'
                }
                
                payload = {
                    'contents': [{
                        'parts': [{
                            'text': f"As a military aviation expert, analyze this aircraft detection for authenticity:\n\n{context}"
                        }]
                    }],
                    'generationConfig': {
                        'temperature': 0.1,
                        'maxOutputTokens': 300
                    }
                }
                
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={self.gemini_api_key}"
                
                async with session.post(url, headers=headers, json=payload) as response:
                    if response.status == 200:
                        data = await response.json()
                        text_content = data['candidates'][0]['content']['parts'][0]['text']
                        return {
                            'provider': 'Google Gemini',
                            'analysis': text_content,
                            'success': True
                        }
                    else:
                        raise Exception(f"HTTP {response.status}")
        except Exception as e:
            logger.error(f"Gemini validation failed: {e}")
            return {'provider': 'Google Gemini', 'success': False, 'error': str(e)}
    
    def _aggregate_ai_responses(self, ai_results: List, aircraft_data: Dict) -> Dict:
        """Aggregate multiple AI validation responses"""
        successful_analyses = []
        failed_providers = []
        
        for result in ai_results:
            if isinstance(result, Exception):
                failed_providers.append(f"Exception: {result}")
                continue
            
            if result.get('success'):
                successful_analyses.append(result)
            else:
                failed_providers.append(result.get('provider', 'Unknown'))
        
        # Extract confidence scores and consensus
        confidence_scores = []
        authenticity_indicators = []
        
        for analysis in successful_analyses:
            content = analysis.get('analysis', '')
            
            # Extract confidence score (simple pattern matching)
            import re
            confidence_match = re.search(r'confidence.*?(\d+)/10|(\d+)%|confidence.*?(\d\.\d+)', content.lower())
            if confidence_match:
                score = confidence_match.group(1) or confidence_match.group(2) or confidence_match.group(3)
                try:
                    confidence_scores.append(float(score))
                except:
                    pass
            
            # Look for authenticity keywords
            if any(word in content.lower() for word in ['authentic', 'genuine', 'legitimate', 'real']):
                authenticity_indicators.append('positive')
            elif any(word in content.lower() for word in ['fake', 'suspicious', 'stale', 'test']):
                authenticity_indicators.append('negative')
            else:
                authenticity_indicators.append('neutral')
        
        # Calculate consensus
        avg_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 5.0
        positive_count = authenticity_indicators.count('positive')
        negative_count = authenticity_indicators.count('negative')
        
        ai_consensus = 'positive' if positive_count > negative_count else ('negative' if negative_count > positive_count else 'neutral')
        
        return {
            'ai_validation_complete': True,
            'providers_used': len(successful_analyses),
            'failed_providers': failed_providers,
            'average_confidence': avg_confidence,
            'ai_consensus': ai_consensus,
            'detailed_analyses': successful_analyses,
            'recommendation': 'APPROVE' if ai_consensus == 'positive' and avg_confidence >= 6.0 else 'REVIEW',
            'validation_timestamp': datetime.now().isoformat()
        }
    
    async def enhanced_military_validation(self, aircraft_data: Dict, current_validation: Dict) -> Dict:
        """
        Enhanced validation combining existing detection with AI analysis
        """
        # Run AI validation
        ai_validation = await self.validate_aircraft_with_ai(aircraft_data, 'Enhanced Military Tracker')
        
        # Combine with existing validation
        enhanced_result = current_validation.copy()
        enhanced_result['ai_validation'] = ai_validation
        
        # Adjust confidence based on AI consensus
        original_confidence = enhanced_result.get('confidence_score', 0.5)
        ai_confidence = ai_validation.get('average_confidence', 5.0) / 10.0
        
        # Weighted combination (70% original, 30% AI)
        enhanced_result['final_confidence'] = (original_confidence * 0.7) + (ai_confidence * 0.3)
        enhanced_result['ai_enhanced'] = True
        
        logger.info(f"AI validation complete - Providers: {ai_validation.get('providers_used', 0)}, "
                   f"Consensus: {ai_validation.get('ai_consensus', 'unknown')}, "
                   f"Recommendation: {ai_validation.get('recommendation', 'REVIEW')}")
        
        return enhanced_result

# Global AI validator instance
ai_validator = AIAircraftValidator()