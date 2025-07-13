import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import json
import io
from typing import Optional
from .lootbox_system import LootboxSystem
from .lootbox_views import LootboxOpenView, LootboxManagementView, LootboxHistoryView

class AdvancedLootboxCommands:
    """Ultra-advanced lootbox commands with quantum and neural AI integration"""
    
    def __init__(self, bot):
        self.bot = bot
        self.lootbox_system = LootboxSystem(bot)
        
    async def advanced_lootbox(self, interaction: discord.Interaction, action: str, lootbox_name: Optional[str] = None, user_target: Optional[discord.Member] = None):
        """Advanced lootbox command with quantum and neural AI features"""
        try:
            await interaction.response.defer(ephemeral=False)
        except discord.InteractionResponded:
            pass
        except Exception as e:
            print(f"Error deferring interaction: {e}")
            return
            
        try:
            if action == "quantum_open":
                await self.handle_quantum_open(interaction, lootbox_name)
            elif action == "neural_analysis":
                await self.handle_neural_analysis(interaction, user_target)
            elif action == "quantum_status":
                await self.handle_quantum_status(interaction, user_target)
            elif action == "probability_storm":
                await self.handle_probability_storm(interaction, lootbox_name)
            elif action == "multiverse_open":
                await self.handle_multiverse_open(interaction, lootbox_name)
            elif action == "consciousness_field":
                await self.handle_consciousness_field(interaction)
            elif action == "reality_anchor":
                await self.handle_reality_anchor(interaction, user_target)
            elif action == "dimensional_rift":
                await self.handle_dimensional_rift(interaction, lootbox_name)
            elif action == "temporal_flux":
                await self.handle_temporal_flux(interaction, user_target)
            elif action == "neural_override":
                await self.handle_neural_override(interaction, user_target)
        except Exception as e:
            try:
                await interaction.followup.send(f"❌ Quantum instability detected: {str(e)}", ephemeral=True)
            except:
                pass
                
    async def handle_quantum_open(self, interaction: discord.Interaction, lootbox_name: Optional[str]):
        """Handle quantum-enhanced lootbox opening"""
        user_id = interaction.user.id
        guild_id = interaction.guild_id
        
        # Initialize quantum chamber
        await self.lootbox_system.quantum_effects.initialize_quantum_chamber(user_id, guild_id)
        
        # Get quantum status
        quantum_status = self.lootbox_system.quantum_effects.get_quantum_status(user_id)
        
        # Find lootbox
        lootboxes = await self.lootbox_system.get_guild_lootboxes(guild_id)
        if not lootboxes:
            await interaction.followup.send("❌ No lootboxes available in this quantum realm!", ephemeral=True)
            return
            
        target_lootbox = None
        if lootbox_name:
            for lootbox in lootboxes:
                if lootbox['name'].lower() == lootbox_name.lower():
                    target_lootbox = lootbox
                    break
        else:
            target_lootbox = lootboxes[0]  # Use first available
        
        if not target_lootbox:
            await interaction.followup.send(f"❌ Lootbox '{lootbox_name}' not found in this quantum dimension!", ephemeral=True)
            return
        
        # Apply quantum probability enhancement
        base_chances = {prize['rarity']: self.lootbox_system.rarities[prize['rarity']]['chance'] 
                       for prize in await self.lootbox_system.get_lootbox_prizes(target_lootbox['id'])}
        
        quantum_chances = await self.lootbox_system.quantum_effects.calculate_quantum_probability(user_id, base_chances)
        
        # Create quantum-enhanced embed
        embed = discord.Embed(
            title="🌌 QUANTUM LOOTBOX OPENING",
            description=f"**Quantum Tier:** {quantum_status['quantum_tier']}\n"
                       f"**Quantum Power:** {quantum_status['quantum_power']:.2%}\n"
                       f"**Reality Stability:** {quantum_status['reality_stability']:.2%}\n"
                       f"**Multiverse Access:** {quantum_status['multiverse_access']:.2%}",
            color=0x8A2BE2
        )
        
        # Add quantum probability modifications
        embed.add_field(
            name="🔮 Quantum Probability Enhancements",
            value="\n".join([f"**{rarity.title()}:** {chance:.3%} → {quantum_chances.get(rarity, chance):.3%}" 
                           for rarity, chance in base_chances.items()]),
            inline=False
        )
        
        # Add quantum recommendations
        embed.add_field(
            name="🧠 Quantum Recommendations",
            value="\n".join(quantum_status['recommendations']),
            inline=False
        )
        
        # Create quantum-enhanced view
        view = QuantumLootboxOpenView(self.lootbox_system, target_lootbox, quantum_chances)
        
        await interaction.followup.send(embed=embed, view=view)
        
    async def handle_neural_analysis(self, interaction: discord.Interaction, user_target: Optional[discord.Member]):
        """Handle neural AI analysis of gambling behavior"""
        target_user = user_target or interaction.user
        user_id = target_user.id
        
        # Get neural analysis
        neural_status = self.lootbox_system.neural_ai.get_neural_status(user_id)
        
        if neural_status.get('status') == 'neural_network_not_initialized':
            await interaction.followup.send(f"❌ Neural network not initialized for {target_user.display_name}!", ephemeral=True)
            return
        
        # Create neural analysis embed
        embed = discord.Embed(
            title="🧠 NEURAL GAMBLING ANALYSIS",
            description=f"**User:** {target_user.display_name}\n**Status:** {neural_status['neural_status'].upper()}",
            color=0x00CED1
        )
        
        # Risk assessment
        risk_info = neural_status['risk_assessment']
        embed.add_field(
            name="⚠️ Risk Assessment",
            value=f"**Overall Risk:** {risk_info['overall_risk']:.2%}\n"
                  f"**Risk Level:** {risk_info['risk_level']}\n"
                  f"**Addiction Risk:** {risk_info['addiction_risk']:.2%}\n"
                  f"**Pattern Risk:** {risk_info['pattern_risk']:.2%}",
            inline=True
        )
        
        # Behavioral patterns
        patterns = neural_status['behavioral_patterns']
        if patterns:
            embed.add_field(
                name="📊 Behavioral Patterns",
                value=f"**Total Sessions:** {patterns.get('total_sessions', 0)}\n"
                      f"**Avg Session Spend:** {patterns.get('average_session_spend', 0):.4f}\n"
                      f"**Avg Session Length:** {patterns.get('average_session_length', 0):.0f}s\n"
                      f"**Risk Profile:** {patterns.get('risk_profile', 'unknown').title()}",
                inline=True
            )
        
        # AI recommendations
        embed.add_field(
            name="🤖 AI Recommendations",
            value="\n".join(neural_status['recommendations']),
            inline=False
        )
        
        # Intervention history
        interventions = neural_status.get('intervention_history', [])
        if interventions:
            recent_interventions = interventions[-3:]  # Last 3 interventions
            intervention_text = "\n".join([f"**{i['type'].title()}** - Risk: {i['risk_score']:.2%}" 
                                         for i in recent_interventions])
            embed.add_field(
                name="🚨 Recent Interventions",
                value=intervention_text,
                inline=False
            )
        
        await interaction.followup.send(embed=embed)
        
    async def handle_quantum_status(self, interaction: discord.Interaction, user_target: Optional[discord.Member]):
        """Handle quantum status display"""
        target_user = user_target or interaction.user
        user_id = target_user.id
        
        # Initialize quantum chamber if needed
        await self.lootbox_system.quantum_effects.initialize_quantum_chamber(user_id, interaction.guild_id)
        
        # Get quantum status
        quantum_status = self.lootbox_system.quantum_effects.get_quantum_status(user_id)
        
        # Create quantum status embed
        embed = discord.Embed(
            title="🌌 QUANTUM STATUS MATRIX",
            description=f"**User:** {target_user.display_name}\n**Quantum Tier:** {quantum_status['quantum_tier']}",
            color=0x8A2BE2
        )
        
        # Quantum parameters
        embed.add_field(
            name="⚡ Quantum Parameters",
            value=f"**Quantum Power:** {quantum_status['quantum_power']:.2%}\n"
                  f"**Reality Stability:** {quantum_status['reality_stability']:.2%}\n"
                  f"**Multiverse Access:** {quantum_status['multiverse_access']:.2%}\n"
                  f"**Probability Field:** {quantum_status['probability_field']:.2%}",
            inline=True
        )
        
        # Quantum states
        embed.add_field(
            name="🔮 Quantum States",
            value=f"**Entanglement:** {quantum_status['quantum_entanglement']:.2%}\n"
                  f"**Temporal Flux:** {quantum_status['temporal_flux']:.2%}\n"
                  f"**Dimensional Shift:** {quantum_status['dimensional_shift']:.2%}\n"
                  f"**Chaos Entropy:** {quantum_status['chaos_entropy']:.2%}",
            inline=True
        )
        
        # Quantum recommendations
        embed.add_field(
            name="🧠 Quantum Insights",
            value="\n".join(quantum_status['recommendations']),
            inline=False
        )
        
        # Add quantum tier explanation
        tier_explanations = {
            "QUANTUM_MASTER": "🌟 Master of quantum probability manipulation",
            "REALITY_BENDER": "🌀 Capable of bending reality through probability",
            "PROBABILITY_ADEPT": "🎯 Skilled in probability manipulation",
            "QUANTUM_INITIATE": "🔰 Beginning to understand quantum mechanics",
            "CLASSICAL_OBSERVER": "👁️ Observing quantum effects without influence"
        }
        
        embed.add_field(
            name="🏆 Quantum Tier Explanation",
            value=tier_explanations.get(quantum_status['quantum_tier'], "Unknown tier"),
            inline=False
        )
        
        await interaction.followup.send(embed=embed)
        
    async def handle_probability_storm(self, interaction: discord.Interaction, lootbox_name: Optional[str]):
        """Handle probability storm activation"""
        user_id = interaction.user.id
        guild_id = interaction.guild_id
        
        # Check quantum power
        quantum_status = self.lootbox_system.quantum_effects.get_quantum_status(user_id)
        if quantum_status.get('quantum_power', 0) < 0.5:
            await interaction.followup.send("❌ Insufficient quantum power! Requires 50% quantum power to activate probability storm.", ephemeral=True)
            return
        
        embed = discord.Embed(
            title="⚡ PROBABILITY STORM ACTIVATED",
            description="Reality is unstable. Probability waves are surging through the quantum field!\n\n"
                       "**Effects:**\n"
                       "🌪️ Chaotic probability fluctuations\n"
                       "⚡ Enhanced rare item chances\n"
                       "🔮 Quantum interference patterns\n"
                       "🌊 Probability lightning strikes",
            color=0xFFD700
        )
        
        embed.add_field(
            name="⚠️ Storm Intensity",
            value=f"**{quantum_status['quantum_power']:.0%}** - Based on your quantum power",
            inline=False
        )
        
        embed.add_field(
            name="🎯 Storm Effects",
            value="• Legendary chances increased by 200%\n"
                  "• Mythic chances increased by 300%\n"
                  "• Common chances decreased by 30%\n"
                  "• Reality anchor destabilized",
            inline=False
        )
        
        await interaction.followup.send(embed=embed)
        
    async def handle_multiverse_open(self, interaction: discord.Interaction, lootbox_name: Optional[str]):
        """Handle multiverse lootbox opening"""
        user_id = interaction.user.id
        guild_id = interaction.guild_id
        
        # Check multiverse access
        quantum_status = self.lootbox_system.quantum_effects.get_quantum_status(user_id)
        if quantum_status.get('multiverse_access', 0) < 0.4:
            await interaction.followup.send("❌ Insufficient multiverse access! Requires 40% multiverse access to open across dimensions.", ephemeral=True)
            return
        
        embed = discord.Embed(
            title="🌀 MULTIVERSE LOOTBOX OPENING",
            description="Opening lootboxes across multiple parallel universes simultaneously!\n\n"
                       "**Timeline A:** Red-tinted reality\n"
                       "**Timeline B:** Blue-tinted reality\n"
                       "**Timeline C:** Green-tinted reality\n\n"
                       "You will receive the best result across all timelines!",
            color=0xFF1493
        )
        
        embed.add_field(
            name="🔮 Multiverse Access Level",
            value=f"**{quantum_status['multiverse_access']:.0%}** - Accessing {int(quantum_status['multiverse_access'] * 5)} parallel universes",
            inline=False
        )
        
        embed.add_field(
            name="⚡ Quantum Advantage",
            value="• Best outcome from multiple universes\n"
                  "• Ghostly overlays from alternate realities\n"
                  "• Probability superposition effects\n"
                  "• Dimensional convergence bonuses",
            inline=False
        )
        
        await interaction.followup.send(embed=embed)
        
    async def handle_consciousness_field(self, interaction: discord.Interaction):
        """Handle consciousness field activation"""
        embed = discord.Embed(
            title="👁️ CONSCIOUSNESS FIELD ACTIVATED",
            description="The observer effect is now active. Your consciousness is directly influencing quantum probability outcomes!\n\n"
                       "**Observer Effect:**\n"
                       "🧠 Your expectations influence reality\n"
                       "💭 Conscious observation changes outcomes\n"
                       "🌊 Consciousness ripples through probability\n"
                       "⚡ Mental focus enhances quantum coherence",
            color=0xFFFFFF
        )
        
        embed.add_field(
            name="🔬 Quantum Mechanics",
            value="• The act of observation changes the outcome\n"
                  "• Consciousness particles influence probability\n"
                  "• Mental state affects quantum coherence\n"
                  "• Observer bias creates reality anchors",
            inline=False
        )
        
        embed.add_field(
            name="⚠️ Warning",
            value="High consciousness levels may cause:\n"
                  "• Reality distortion\n"
                  "• Temporal anomalies\n"
                  "• Probability cascades\n"
                  "• Quantum entanglement",
            inline=False
        )
        
        await interaction.followup.send(embed=embed)
        
    async def handle_reality_anchor(self, interaction: discord.Interaction, user_target: Optional[discord.Member]):
        """Handle reality anchor management"""
        target_user = user_target or interaction.user
        user_id = target_user.id
        
        # Get quantum state
        quantum_state = self.lootbox_system.quantum_effects.quantum_states.get(user_id, {})
        reality_anchor = quantum_state.get('reality_anchor', 0.5)
        
        # Determine reality status
        if reality_anchor > 0.8:
            status = "STABLE"
            color = 0x00FF00
            description = "Reality is solid and predictable"
        elif reality_anchor > 0.6:
            status = "MINOR_FLUCTUATIONS"
            color = 0xFFFF00
            description = "Reality shows minor instabilities"
        elif reality_anchor > 0.4:
            status = "UNSTABLE"
            color = 0xFF8C00
            description = "Reality is becoming unpredictable"
        elif reality_anchor > 0.2:
            status = "CRITICAL_INSTABILITY"
            color = 0xFF4500
            description = "Reality is highly unstable - chaos mode active"
        else:
            status = "REALITY_COLLAPSE"
            color = 0xFF0000
            description = "Reality is collapsing - maximum chaos mode"
        
        embed = discord.Embed(
            title="⚓ REALITY ANCHOR STATUS",
            description=f"**User:** {target_user.display_name}\n"
                       f"**Status:** {status}\n"
                       f"**Description:** {description}",
            color=color
        )
        
        embed.add_field(
            name="📊 Reality Metrics",
            value=f"**Anchor Strength:** {reality_anchor:.2%}\n"
                  f"**Stability Index:** {reality_anchor * 100:.1f}/100\n"
                  f"**Chaos Level:** {(1 - reality_anchor) * 100:.1f}%",
            inline=True
        )
        
        # Add effects based on reality anchor level
        if reality_anchor < 0.3:
            embed.add_field(
                name="🌪️ Chaos Effects Active",
                value="• Extreme probability fluctuations\n"
                      "• Reality distortion fields\n"
                      "• Unpredictable outcomes\n"
                      "• Dimensional bleeding",
                inline=False
            )
        elif reality_anchor < 0.6:
            embed.add_field(
                name="⚡ Instability Effects",
                value="• Moderate probability shifts\n"
                      "• Minor reality glitches\n"
                      "• Occasional anomalies\n"
                      "• Quantum interference",
                inline=False
            )
        else:
            embed.add_field(
                name="✅ Stable Reality",
                value="• Predictable outcomes\n"
                      "• Minimal chaos effects\n"
                      "• Standard probability\n"
                      "• Reality coherence maintained",
                inline=False
            )
        
        await interaction.followup.send(embed=embed)
        
    async def handle_dimensional_rift(self, interaction: discord.Interaction, lootbox_name: Optional[str]):
        """Handle dimensional rift opening"""
        embed = discord.Embed(
            title="🌀 DIMENSIONAL RIFT OPENED",
            description="A tear in reality has appeared, connecting to alternate dimensions!\n\n"
                       "**Rift Effects:**\n"
                       "💫 Reality tears with magenta energy\n"
                       "⚡ Dimensional instability\n"
                       "🌊 Cross-dimensional item flow\n"
                       "🔮 Probability distortion fields",
            color=0xFF00FF
        )
        
        embed.add_field(
            name="⚠️ Dimensional Hazards",
            value="• Reality may become unstable\n"
                  "• Probability laws may not apply\n"
                  "• Items from other dimensions possible\n"
                  "• Quantum entanglement risk",
            inline=False
        )
        
        embed.add_field(
            name="🎁 Rift Rewards",
            value="• Access to dimensional exclusive items\n"
                  "• Enhanced rare item chances\n"
                  "• Unique cross-dimensional prizes\n"
                  "• Reality-bending experiences",
            inline=False
        )
        
        await interaction.followup.send(embed=embed)
        
    async def handle_temporal_flux(self, interaction: discord.Interaction, user_target: Optional[discord.Member]):
        """Handle temporal flux analysis"""
        target_user = user_target or interaction.user
        user_id = target_user.id
        
        # Get quantum state
        quantum_state = self.lootbox_system.quantum_effects.quantum_states.get(user_id, {})
        temporal_flux = quantum_state.get('temporal_flux', 0.0)
        
        # Determine temporal status
        if temporal_flux > 0.8:
            status = "TEMPORAL_MASTER"
            color = 0x8A2BE2
            description = "Master of time manipulation"
        elif temporal_flux > 0.6:
            status = "TIME_BENDER"
            color = 0x9932CC
            description = "Capable of bending time streams"
        elif temporal_flux > 0.4:
            status = "TEMPORAL_ADEPT"
            color = 0xDA70D6
            description = "Skilled in temporal manipulation"
        elif temporal_flux > 0.2:
            status = "TIME_SENSITIVE"
            color = 0xDDA0DD
            description = "Sensitive to temporal fluctuations"
        else:
            status = "TEMPORAL_NOVICE"
            color = 0xE6E6FA
            description = "New to temporal mechanics"
        
        embed = discord.Embed(
            title="⏰ TEMPORAL FLUX ANALYSIS",
            description=f"**User:** {target_user.display_name}\n"
                       f"**Status:** {status}\n"
                       f"**Description:** {description}",
            color=color
        )
        
        embed.add_field(
            name="🌀 Temporal Metrics",
            value=f"**Flux Level:** {temporal_flux:.2%}\n"
                  f"**Time Distortion:** {temporal_flux * 100:.1f}%\n"
                  f"**Chronology Stability:** {(1 - temporal_flux) * 100:.1f}%",
            inline=True
        )
        
        # Add temporal effects
        if temporal_flux > 0.7:
            embed.add_field(
                name="⚡ High Flux Effects",
                value="• Past losses influence future wins\n"
                      "• Temporal echoes in probability\n"
                      "• Time-displaced rewards\n"
                      "• Chronological anomalies",
                inline=False
            )
        elif temporal_flux > 0.4:
            embed.add_field(
                name="🔮 Moderate Flux Effects",
                value="• Slight temporal influence\n"
                      "• Minor time distortions\n"
                      "• Temporal probability shifts\n"
                      "• Chronological awareness",
                inline=False
            )
        else:
            embed.add_field(
                name="⏳ Low Flux Effects",
                value="• Standard temporal flow\n"
                      "• Minimal time influence\n"
                      "• Normal chronology\n"
                      "• Stable time stream",
                inline=False
            )
        
        await interaction.followup.send(embed=embed)
        
    async def handle_neural_override(self, interaction: discord.Interaction, user_target: Optional[discord.Member]):
        """Handle neural override activation"""
        target_user = user_target or interaction.user
        user_id = target_user.id
        
        # Check if user has neural network
        if user_id not in self.lootbox_system.neural_ai.neural_networks:
            await interaction.followup.send("❌ Neural network not found! User must open lootboxes first to initialize neural pathways.", ephemeral=True)
            return
        
        embed = discord.Embed(
            title="🧠 NEURAL OVERRIDE ACTIVATED",
            description=f"**Target:** {target_user.display_name}\n\n"
                       "Neural pathways are being overridden by advanced AI systems!\n\n"
                       "**Override Effects:**\n"
                       "🤖 AI-controlled probability enhancement\n"
                       "🧠 Neural network optimization\n"
                       "⚡ Synaptic gambling pattern analysis\n"
                       "🔮 Behavioral prediction algorithms",
            color=0x00CED1
        )
        
        embed.add_field(
            name="🔬 Neural Analysis",
            value="• Real-time behavioral monitoring\n"
                  "• Addiction risk assessment\n"
                  "• Optimal reward timing\n"
                  "• Pattern recognition enhancement",
            inline=False
        )
        
        embed.add_field(
            name="⚠️ Override Warning",
            value="Neural override may cause:\n"
                  "• Altered decision-making patterns\n"
                  "• Enhanced risk assessment\n"
                  "• Modified reward responses\n"
                  "• AI-guided gambling behavior",
            inline=False
        )
        
        await interaction.followup.send(embed=embed)

class QuantumLootboxOpenView(discord.ui.View):
    """Quantum-enhanced lootbox opening view"""
    
    def __init__(self, lootbox_system, lootbox, quantum_chances):
        super().__init__(timeout=300)
        self.lootbox_system = lootbox_system
        self.lootbox = lootbox
        self.quantum_chances = quantum_chances
        
    @discord.ui.button(label="🌌 Quantum Open", style=discord.ButtonStyle.primary, emoji="⚡")
    async def quantum_open(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Quantum-enhanced lootbox opening"""
        try:
            await interaction.response.defer()
            
            user_id = interaction.user.id
            guild_id = interaction.guild_id
            
            # Check daily limit
            opens_today, max_opens = await self.lootbox_system.check_daily_limit(user_id, guild_id, self.lootbox['id'])
            if opens_today >= max_opens:
                await interaction.followup.send("❌ Daily quantum limit reached! Reality anchor requires rest.", ephemeral=True)
                return
            
            # Select prize with quantum enhancement
            selected_prize = await self.lootbox_system.select_prize(self.lootbox['id'], user_id, guild_id)
            
            if not selected_prize:
                await interaction.followup.send("❌ Quantum instability prevents prize selection!", ephemeral=True)
                return
            
            # Create quantum-enhanced animation
            animation_frames = []
            for i in range(45):  # 45 frames for smooth animation
                frame = await self.lootbox_system.create_reel_frame(self.lootbox['id'], i, selected_prize, user_id)
                animation_frames.append(frame)
            
            # Create animated GIF with quantum effects
            gif_data = await self.lootbox_system.create_animated_gif(animation_frames)
            
            # Create quantum result embed
            embed = discord.Embed(
                title="🌌 QUANTUM LOOTBOX RESULT",
                description=f"**Quantum Prize:** {selected_prize['name']}\n"
                           f"**Rarity:** {selected_prize['rarity'].title()}\n"
                           f"**Description:** {selected_prize['description']}",
                color=self.lootbox_system.rarities[selected_prize['rarity']]['color']
            )
            
            # Add quantum effects description
            quantum_effects = []
            if selected_prize['rarity'] in ['legendary', 'mythic']:
                quantum_effects.append("⚡ Lightning effects applied")
                quantum_effects.append("🌊 Energy pulse generated")
            
            if selected_prize['rarity'] == 'mythic':
                quantum_effects.append("🌀 Dimensional rift opened")
                quantum_effects.append("👁️ Consciousness field activated")
                quantum_effects.append("⏰ Time distortion applied")
            
            if quantum_effects:
                embed.add_field(
                    name="🔮 Quantum Effects Applied",
                    value="\n".join(quantum_effects),
                    inline=False
                )
            
            # Award the prize
            await self.lootbox_system.award_prize(user_id, guild_id, selected_prize)
            
            # Record opening
            await self.lootbox_system.record_opening(user_id, guild_id, self.lootbox['id'], 
                                                   selected_prize['id'], 
                                                   self.lootbox['cost_amount'],
                                                   selected_prize)
            
            # Send result with quantum animation
            file = discord.File(io.BytesIO(gif_data), filename="quantum_lootbox.gif")
            await interaction.followup.send(embed=embed, file=file)
            
        except Exception as e:
            await interaction.followup.send(f"❌ Quantum instability error: {str(e)}", ephemeral=True)