import discord
import asyncio
import random
import json
import sqlite3
import io
import base64
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import numpy as np
import math

class NeuralLootboxAI:
    """Neural network-inspired lootbox AI system - machine learning gambling psychology"""
    
    def __init__(self, lootbox_system):
        self.lootbox_system = lootbox_system
        self.neural_networks = {}
        self.behavioral_patterns = {}
        self.addiction_prevention = {}
        self.reward_conditioning = {}
        
    async def initialize_neural_network(self, user_id: int, guild_id: int):
        """Initialize neural network for user gambling behavior"""
        if user_id not in self.neural_networks:
            self.neural_networks[user_id] = {
                'input_layer': {
                    'time_of_day': 0.0,
                    'previous_results': [],
                    'spending_pattern': 0.0,
                    'session_length': 0.0,
                    'emotional_state': 0.5,
                    'social_pressure': 0.0,
                    'dopamine_level': 0.5,
                    'frustration_index': 0.0,
                    'satisfaction_score': 0.5,
                    'risk_tolerance': 0.5
                },
                'hidden_layers': {
                    'pattern_recognition': [0.0] * 10,
                    'addiction_monitoring': [0.0] * 8,
                    'reward_prediction': [0.0] * 12,
                    'behavioral_adaptation': [0.0] * 6
                },
                'output_layer': {
                    'recommended_action': 'continue',
                    'reward_timing': 0.5,
                    'difficulty_adjustment': 0.0,
                    'intervention_needed': False,
                    'optimal_prize_type': 'balanced'
                },
                'learning_rate': 0.1,
                'memory_decay': 0.95,
                'adaptation_speed': 0.05
            }
    
    async def analyze_gambling_behavior(self, user_id: int, session_data: dict) -> dict:
        """Analyze user's gambling behavior using neural network"""
        await self.initialize_neural_network(user_id, 0)
        
        network = self.neural_networks[user_id]
        
        # Update input layer with session data
        network['input_layer']['time_of_day'] = self.calculate_time_factor()
        network['input_layer']['session_length'] = min(1.0, session_data.get('session_length', 0) / 3600)  # Normalize to hours
        network['input_layer']['spending_pattern'] = self.calculate_spending_pattern(user_id, session_data)
        
        # Process through hidden layers
        self.process_pattern_recognition(network)
        self.process_addiction_monitoring(network)
        self.process_reward_prediction(network)
        self.process_behavioral_adaptation(network)
        
        # Generate output decisions
        output = self.generate_neural_output(network)
        
        # Update learning parameters
        self.update_neural_learning(user_id, session_data, output)
        
        return output
    
    def calculate_time_factor(self) -> float:
        """Calculate time-based addiction risk factor"""
        current_hour = datetime.now().hour
        
        # Higher risk during late night hours
        if 22 <= current_hour or current_hour <= 6:
            return 0.8  # High risk
        elif 12 <= current_hour <= 18:
            return 0.3  # Low risk
        else:
            return 0.5  # Medium risk
    
    def calculate_spending_pattern(self, user_id: int, session_data: dict) -> float:
        """Calculate spending pattern risk score"""
        if user_id not in self.behavioral_patterns:
            return 0.5
        
        pattern = self.behavioral_patterns[user_id]
        recent_spending = session_data.get('amount_spent', 0)
        average_spending = pattern.get('average_session_spend', 0)
        
        if average_spending == 0:
            return 0.5
        
        # Calculate deviation from normal spending
        deviation = recent_spending / average_spending
        
        if deviation > 2.0:
            return 0.9  # High risk - spending much more than usual
        elif deviation > 1.5:
            return 0.7  # Medium-high risk
        elif deviation < 0.5:
            return 0.3  # Low risk - spending less than usual
        else:
            return 0.5  # Normal risk
    
    def process_pattern_recognition(self, network: dict):
        """Process pattern recognition hidden layer"""
        input_layer = network['input_layer']
        hidden = network['hidden_layers']['pattern_recognition']
        
        # Simulate neural network pattern recognition
        hidden[0] = input_layer['time_of_day'] * 0.8 + input_layer['emotional_state'] * 0.2
        hidden[1] = input_layer['spending_pattern'] * 0.9 + input_layer['frustration_index'] * 0.1
        hidden[2] = input_layer['session_length'] * 0.7 + input_layer['dopamine_level'] * 0.3
        hidden[3] = input_layer['satisfaction_score'] * 0.6 + input_layer['social_pressure'] * 0.4
        
        # Apply activation function (sigmoid)
        for i in range(len(hidden)):
            hidden[i] = 1 / (1 + math.exp(-hidden[i]))
    
    def process_addiction_monitoring(self, network: dict):
        """Process addiction monitoring hidden layer"""
        input_layer = network['input_layer']
        hidden = network['hidden_layers']['addiction_monitoring']
        
        # Addiction risk indicators
        hidden[0] = input_layer['time_of_day'] * input_layer['session_length']  # Late night + long session
        hidden[1] = input_layer['spending_pattern'] * input_layer['frustration_index']  # High spend + frustration
        hidden[2] = (1 - input_layer['satisfaction_score']) * input_layer['dopamine_level']  # Low satisfaction + high dopamine
        hidden[3] = input_layer['emotional_state'] * input_layer['social_pressure']  # Emotional + social factors
        
        # Apply activation and normalization
        for i in range(len(hidden)):
            hidden[i] = max(0, min(1, hidden[i]))
    
    def process_reward_prediction(self, network: dict):
        """Process reward prediction hidden layer"""
        input_layer = network['input_layer']
        hidden = network['hidden_layers']['reward_prediction']
        
        # Predict optimal reward timing and type
        recent_results = input_layer['previous_results'][-5:] if input_layer['previous_results'] else []
        
        if len(recent_results) > 0:
            # Analyze recent win/loss pattern
            win_rate = sum(1 for r in recent_results if r['won']) / len(recent_results)
            loss_streak = 0
            for r in reversed(recent_results):
                if not r['won']:
                    loss_streak += 1
                else:
                    break
            
            hidden[0] = win_rate
            hidden[1] = min(1.0, loss_streak / 5)  # Normalize loss streak
            hidden[2] = input_layer['frustration_index'] * (1 - win_rate)
        
        # Predict optimal intervention timing
        hidden[3] = input_layer['dopamine_level'] * input_layer['session_length']
        hidden[4] = input_layer['spending_pattern'] * input_layer['time_of_day']
    
    def process_behavioral_adaptation(self, network: dict):
        """Process behavioral adaptation hidden layer"""
        input_layer = network['input_layer']
        hidden = network['hidden_layers']['behavioral_adaptation']
        
        # Adapt system behavior based on user patterns
        hidden[0] = input_layer['risk_tolerance'] * input_layer['emotional_state']
        hidden[1] = input_layer['satisfaction_score'] * (1 - input_layer['frustration_index'])
        hidden[2] = input_layer['dopamine_level'] * input_layer['social_pressure']
        
        # Apply learning rate decay
        learning_rate = network['learning_rate']
        for i in range(len(hidden)):
            hidden[i] = hidden[i] * learning_rate + hidden[i] * (1 - learning_rate)
    
    def generate_neural_output(self, network: dict) -> dict:
        """Generate output decisions from neural network"""
        hidden_layers = network['hidden_layers']
        
        # Combine all hidden layer outputs
        pattern_score = sum(hidden_layers['pattern_recognition']) / len(hidden_layers['pattern_recognition'])
        addiction_score = sum(hidden_layers['addiction_monitoring']) / len(hidden_layers['addiction_monitoring'])
        reward_score = sum(hidden_layers['reward_prediction']) / len(hidden_layers['reward_prediction'])
        adaptation_score = sum(hidden_layers['behavioral_adaptation']) / len(hidden_layers['behavioral_adaptation'])
        
        # Generate recommendations
        output = {
            'pattern_recognition_score': pattern_score,
            'addiction_risk_score': addiction_score,
            'reward_prediction_score': reward_score,
            'behavioral_adaptation_score': adaptation_score,
            'overall_risk_assessment': (addiction_score + pattern_score) / 2,
            'recommended_action': self.determine_recommended_action(addiction_score, pattern_score),
            'intervention_needed': addiction_score > 0.7,
            'optimal_prize_type': self.determine_optimal_prize_type(reward_score),
            'difficulty_adjustment': self.calculate_difficulty_adjustment(pattern_score, addiction_score),
            'session_recommendations': self.generate_session_recommendations(addiction_score, pattern_score)
        }
        
        return output
    
    def determine_recommended_action(self, addiction_score: float, pattern_score: float) -> str:
        """Determine recommended action based on neural analysis"""
        if addiction_score > 0.8:
            return 'immediate_intervention'
        elif addiction_score > 0.6:
            return 'gentle_warning'
        elif pattern_score > 0.7:
            return 'continue_with_monitoring'
        elif pattern_score < 0.3:
            return 'encourage_engagement'
        else:
            return 'continue_normal'
    
    def determine_optimal_prize_type(self, reward_score: float) -> str:
        """Determine optimal prize type based on reward prediction"""
        if reward_score > 0.8:
            return 'high_value_rare'
        elif reward_score > 0.6:
            return 'medium_value_consistent'
        elif reward_score > 0.4:
            return 'balanced_variety'
        elif reward_score > 0.2:
            return 'common_frequent'
        else:
            return 'minimal_rewards'
    
    def calculate_difficulty_adjustment(self, pattern_score: float, addiction_score: float) -> float:
        """Calculate difficulty adjustment to maintain healthy engagement"""
        if addiction_score > 0.7:
            return -0.2  # Make it easier to reduce frustration
        elif pattern_score > 0.8:
            return 0.1   # Slight increase in difficulty
        elif pattern_score < 0.3:
            return -0.1  # Slight decrease in difficulty
        else:
            return 0.0   # No adjustment needed
    
    def generate_session_recommendations(self, addiction_score: float, pattern_score: float) -> list:
        """Generate personalized session recommendations"""
        recommendations = []
        
        if addiction_score > 0.7:
            recommendations.append("🛡️ Consider taking a break - your risk indicators are elevated")
            recommendations.append("💡 Set a spending limit for this session")
            recommendations.append("⏰ Try setting a time limit for your gaming session")
        
        if pattern_score > 0.8:
            recommendations.append("🎯 You're in a good flow - this might be a good time to try for rare items")
            recommendations.append("💪 Your pattern recognition is strong - trust your instincts")
        
        if pattern_score < 0.3:
            recommendations.append("🔄 Consider trying a different lootbox or strategy")
            recommendations.append("📊 Your current approach might benefit from adjustment")
        
        return recommendations if recommendations else ["✨ Continue enjoying your lootbox experience responsibly"]
    
    def update_neural_learning(self, user_id: int, session_data: dict, output: dict):
        """Update neural network learning parameters"""
        if user_id not in self.neural_networks:
            return
        
        network = self.neural_networks[user_id]
        
        # Update previous results
        if 'result' in session_data:
            network['input_layer']['previous_results'].append(session_data['result'])
            # Keep only last 20 results
            if len(network['input_layer']['previous_results']) > 20:
                network['input_layer']['previous_results'].pop(0)
        
        # Update emotional state based on results
        if session_data.get('won', False):
            network['input_layer']['emotional_state'] = min(1.0, network['input_layer']['emotional_state'] + 0.1)
            network['input_layer']['satisfaction_score'] = min(1.0, network['input_layer']['satisfaction_score'] + 0.05)
            network['input_layer']['frustration_index'] = max(0.0, network['input_layer']['frustration_index'] - 0.1)
        else:
            network['input_layer']['emotional_state'] = max(0.0, network['input_layer']['emotional_state'] - 0.05)
            network['input_layer']['satisfaction_score'] = max(0.0, network['input_layer']['satisfaction_score'] - 0.03)
            network['input_layer']['frustration_index'] = min(1.0, network['input_layer']['frustration_index'] + 0.08)
        
        # Apply memory decay
        memory_decay = network['memory_decay']
        for key in network['input_layer']:
            if isinstance(network['input_layer'][key], (int, float)):
                network['input_layer'][key] *= memory_decay
        
        # Update behavioral patterns
        self.update_behavioral_patterns(user_id, session_data, output)
    
    def update_behavioral_patterns(self, user_id: int, session_data: dict, output: dict):
        """Update long-term behavioral patterns"""
        if user_id not in self.behavioral_patterns:
            self.behavioral_patterns[user_id] = {
                'total_sessions': 0,
                'average_session_spend': 0.0,
                'average_session_length': 0.0,
                'win_rate': 0.0,
                'favorite_times': [],
                'risk_profile': 'balanced',
                'intervention_history': [],
                'satisfaction_trend': []
            }
        
        pattern = self.behavioral_patterns[user_id]
        
        # Update session statistics
        pattern['total_sessions'] += 1
        
        # Update spending average
        session_spend = session_data.get('amount_spent', 0)
        pattern['average_session_spend'] = (
            (pattern['average_session_spend'] * (pattern['total_sessions'] - 1) + session_spend) 
            / pattern['total_sessions']
        )
        
        # Update session length average
        session_length = session_data.get('session_length', 0)
        pattern['average_session_length'] = (
            (pattern['average_session_length'] * (pattern['total_sessions'] - 1) + session_length) 
            / pattern['total_sessions']
        )
        
        # Update satisfaction trend
        satisfaction = session_data.get('satisfaction', 0.5)
        pattern['satisfaction_trend'].append(satisfaction)
        if len(pattern['satisfaction_trend']) > 10:
            pattern['satisfaction_trend'].pop(0)
        
        # Record intervention if needed
        if output.get('intervention_needed', False):
            pattern['intervention_history'].append({
                'timestamp': datetime.now(),
                'type': output.get('recommended_action', 'unknown'),
                'risk_score': output.get('addiction_risk_score', 0)
            })
    
    async def create_neural_visualization(self, image: Image.Image, neural_state: dict) -> Image.Image:
        """Create neural network visualization overlay"""
        width, height = image.size
        neural_viz = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(neural_viz)
        
        # Draw neural network nodes
        pattern_score = neural_state.get('pattern_recognition_score', 0)
        addiction_score = neural_state.get('addiction_risk_score', 0)
        
        # Neural network visualization
        if pattern_score > 0.5:
            # Active neural pathways
            for i in range(int(pattern_score * 10)):
                x = random.randint(0, width)
                y = random.randint(0, height)
                
                # Neural node
                node_color = (0, 255, 255, int(pattern_score * 200))
                draw.ellipse([(x-3, y-3), (x+3, y+3)], fill=node_color)
                
                # Neural connections
                for j in range(3):
                    end_x = x + random.randint(-30, 30)
                    end_y = y + random.randint(-30, 30)
                    
                    connection_color = (0, 255, 255, int(pattern_score * 100))
                    draw.line([(x, y), (end_x, end_y)], fill=connection_color, width=1)
        
        # Addiction warning overlay
        if addiction_score > 0.6:
            # Warning neural pattern
            center_x, center_y = width // 2, height // 2
            for radius in range(10, 80, 15):
                alpha = int(addiction_score * 150)
                warning_color = (255, 165, 0, alpha)  # Orange warning
                draw.ellipse([
                    (center_x - radius, center_y - radius),
                    (center_x + radius, center_y + radius)
                ], outline=warning_color, width=2)
        
        return Image.alpha_composite(image, neural_viz)
    
    def get_neural_status(self, user_id: int) -> dict:
        """Get comprehensive neural analysis status"""
        if user_id not in self.neural_networks:
            return {"status": "neural_network_not_initialized"}
        
        network = self.neural_networks[user_id]
        patterns = self.behavioral_patterns.get(user_id, {})
        
        return {
            "neural_status": "active",
            "pattern_recognition": network['hidden_layers']['pattern_recognition'],
            "addiction_monitoring": network['hidden_layers']['addiction_monitoring'],
            "behavioral_patterns": patterns,
            "risk_assessment": self.calculate_overall_risk(network),
            "recommendations": self.generate_neural_recommendations(network, patterns),
            "intervention_history": patterns.get('intervention_history', []),
            "satisfaction_trend": patterns.get('satisfaction_trend', [])
        }
    
    def calculate_overall_risk(self, network: dict) -> dict:
        """Calculate overall risk assessment"""
        addiction_layer = network['hidden_layers']['addiction_monitoring']
        pattern_layer = network['hidden_layers']['pattern_recognition']
        
        addiction_risk = sum(addiction_layer) / len(addiction_layer)
        pattern_risk = sum(pattern_layer) / len(pattern_layer)
        
        overall_risk = (addiction_risk + pattern_risk) / 2
        
        if overall_risk > 0.8:
            risk_level = "CRITICAL"
        elif overall_risk > 0.6:
            risk_level = "HIGH"
        elif overall_risk > 0.4:
            risk_level = "MODERATE"
        elif overall_risk > 0.2:
            risk_level = "LOW"
        else:
            risk_level = "MINIMAL"
        
        return {
            "overall_risk": overall_risk,
            "risk_level": risk_level,
            "addiction_risk": addiction_risk,
            "pattern_risk": pattern_risk
        }
    
    def generate_neural_recommendations(self, network: dict, patterns: dict) -> list:
        """Generate AI-powered recommendations"""
        recommendations = []
        
        risk_assessment = self.calculate_overall_risk(network)
        
        if risk_assessment['risk_level'] == "CRITICAL":
            recommendations.append("🚨 IMMEDIATE ATTENTION: High addiction risk detected")
            recommendations.append("🛑 Consider stopping for today and seeking support")
        elif risk_assessment['risk_level'] == "HIGH":
            recommendations.append("⚠️ Elevated risk indicators - consider taking a break")
            recommendations.append("💡 Set strict limits for this session")
        elif risk_assessment['risk_level'] == "MODERATE":
            recommendations.append("📊 Monitor your spending and time carefully")
            recommendations.append("⏰ Consider setting session time limits")
        else:
            recommendations.append("✅ Your gambling behavior appears healthy")
            recommendations.append("🎯 Continue enjoying responsibly")
        
        # Add pattern-specific recommendations
        if patterns.get('total_sessions', 0) > 10:
            satisfaction_trend = patterns.get('satisfaction_trend', [])
            if satisfaction_trend and len(satisfaction_trend) > 3:
                recent_satisfaction = sum(satisfaction_trend[-3:]) / 3
                if recent_satisfaction < 0.3:
                    recommendations.append("📉 Your satisfaction has been declining - try a different approach")
        
        return recommendations