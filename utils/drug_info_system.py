import aiohttp
import json
import asyncio
from typing import Dict, List, Optional, Any
import discord
from discord.ext import commands
import urllib.parse
import re


class DrugInfoSystem:
    """Educational drug information lookup system for harm reduction and awareness"""
    
    def __init__(self):
        self.session = None
        
    async def get_session(self):
        """Get or create aiohttp session"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
        return self.session
    
    async def search_drug_info(self, drug_name: str) -> Dict[str, Any]:
        """
        Search for educational drug information from multiple reliable sources
        Returns comprehensive factual information for harm reduction purposes
        """
        try:
            session = await self.get_session()
            
            # Search multiple educational databases
            results = {}
            
            # Try PubChem database first (public chemical database)
            pubchem_info = await self._search_pubchem(session, drug_name)
            if pubchem_info:
                results.update(pubchem_info)
            
            # Search DrugBank Open Data (comprehensive drug database)
            drugbank_info = await self._search_drugbank_open(session, drug_name)
            if drugbank_info:
                results.update(drugbank_info)
            
            # Search OpenFDA for drug label information
            openfda_info = await self._search_openfda(session, drug_name)
            if openfda_info:
                results.update(openfda_info)
            
            # Search ChEMBL for bioactivity data
            chembl_info = await self._search_chembl(session, drug_name)
            if chembl_info:
                results.update(chembl_info)
            
            # Add comprehensive harm reduction information
            harm_reduction_info = self._get_comprehensive_harm_reduction_info(drug_name.lower())
            if harm_reduction_info:
                results.update(harm_reduction_info)
            
            # Add drug interaction warnings
            interaction_info = self._get_drug_interactions(drug_name.lower())
            if interaction_info:
                results.update(interaction_info)
            
            return results
            
        except Exception as e:
            print(f"Error searching drug info: {e}")
            return {"error": "Unable to retrieve drug information"}
    
    async def _search_pubchem(self, session: aiohttp.ClientSession, drug_name: str) -> Optional[Dict]:
        """Search PubChem database for chemical information"""
        try:
            # Search PubChem REST API
            search_url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{drug_name}/property/MolecularFormula,MolecularWeight,IUPACName/JSON"
            
            timeout = aiohttp.ClientTimeout(total=10)
            async with session.get(search_url, timeout=timeout) as response:
                if response.status == 200:
                    data = await response.json()
                    if 'PropertyTable' in data and 'Properties' in data['PropertyTable']:
                        props = data['PropertyTable']['Properties'][0]
                        return {
                            "molecular_formula": props.get('MolecularFormula', 'Unknown'),
                            "molecular_weight": props.get('MolecularWeight', 'Unknown'),
                            "iupac_name": props.get('IUPACName', 'Unknown'),
                            "source": "PubChem Database"
                        }
        except Exception as e:
            print(f"PubChem search error: {e}")
            return None
    
    def _get_harm_reduction_info(self, drug_name: str) -> Dict[str, Any]:
        """Provide educational harm reduction information"""
        
        # Basic educational information for common substances
        harm_reduction_db = {
            "alcohol": {
                "category": "Depressant",
                "effects": "Central nervous system depression, impaired coordination",
                "risks": "Liver damage, addiction, respiratory depression",
                "harm_reduction": "Stay hydrated, don't drink and drive, know your limits",
                "emergency": "Call emergency services if someone is unconscious or has trouble breathing"
            },
            "cannabis": {
                "category": "Depressant/Hallucinogen",
                "effects": "Relaxation, altered perception, increased appetite",
                "risks": "Impaired driving, potential dependency, lung irritation if smoked",
                "harm_reduction": "Start low, avoid driving, use clean equipment",
                "emergency": "Seek help if experiencing panic or severe anxiety"
            },
            "caffeine": {
                "category": "Stimulant",
                "effects": "Increased alertness, elevated heart rate",
                "risks": "Anxiety, insomnia, dependency, heart palpitations",
                "harm_reduction": "Limit intake, avoid late in day, stay hydrated",
                "emergency": "Seek help for chest pain or severe anxiety"
            },
            "nicotine": {
                "category": "Stimulant",
                "effects": "Increased alertness, mood alteration",
                "risks": "High addiction potential, cardiovascular disease, cancer",
                "harm_reduction": "Consider cessation programs, avoid secondhand smoke",
                "emergency": "Seek help for nicotine poisoning symptoms"
            }
        }
        
        # Check for illegal/dangerous substances and provide warnings
        dangerous_substances = [
            "heroin", "fentanyl", "cocaine", "methamphetamine", "lsd", 
            "mdma", "ecstasy", "oxycodone", "percocet", "morphine",
            "ketamine", "pcp", "dmt", "amphetamine"
        ]
        
        if any(dangerous in drug_name for dangerous in dangerous_substances):
            return {
                "warning": "⚠️ DANGEROUS SUBSTANCE WARNING",
                "message": "This substance carries serious health risks including addiction, overdose, and death",
                "resources": [
                    "SAMHSA National Helpline: 1-800-662-4357",
                    "Crisis Text Line: Text HOME to 741741",
                    "National Suicide Prevention Lifeline: 988"
                ],
                "harm_reduction": "The safest option is not to use. If you or someone you know needs help, please reach out to professionals.",
                "category": "Controlled/Illegal Substance"
            }
        
        # Return specific info if available
        if drug_name in harm_reduction_db:
            return harm_reduction_db[drug_name]
        
        # Generic educational response
        return {
            "message": "Educational information lookup - consult healthcare professionals for medical advice",
            "resources": [
                "Talk to your doctor or pharmacist",
                "Visit drugs.com or webmd.com for more information",
                "Contact poison control: 1-800-222-1222"
            ],
            "disclaimer": "This is educational information only, not medical advice"
        }
    
    def create_info_embed(self, drug_name: str, info: Dict[str, Any]) -> discord.Embed:
        """Create Discord embed with drug information"""
        
        if "error" in info:
            embed = discord.Embed(
                title="❌ Information Unavailable",
                description=info["error"],
                color=0xff0000
            )
            return embed
        
        # Warning embed for dangerous substances
        if "warning" in info:
            embed = discord.Embed(
                title=f"🔍 {drug_name.title()} - {info['warning']}",
                description=info["message"],
                color=0xff0000
            )
            
            if "resources" in info:
                resources_text = "\n".join([f"• {resource}" for resource in info["resources"]])
                embed.add_field(
                    name="🆘 Get Help",
                    value=resources_text,
                    inline=False
                )
            
            if "harm_reduction" in info:
                embed.add_field(
                    name="ℹ️ Important",
                    value=info["harm_reduction"],
                    inline=False
                )
            
            embed.set_footer(text="If this is an emergency, call 911 immediately")
            return embed
        
        # Regular educational embed
        embed = discord.Embed(
            title=f"🔍 Drug Information: {drug_name.title()}",
            color=0x3498db
        )
        
        # Add chemical information if available
        if "molecular_formula" in info:
            embed.add_field(
                name="🧪 Chemical Formula",
                value=info["molecular_formula"],
                inline=True
            )
        
        if "molecular_weight" in info:
            embed.add_field(
                name="⚖️ Molecular Weight",
                value=f"{info['molecular_weight']} g/mol",
                inline=True
            )
        
        if "category" in info:
            embed.add_field(
                name="📋 Category",
                value=info["category"],
                inline=True
            )
        
        if "effects" in info:
            embed.add_field(
                name="🎯 Effects",
                value=info["effects"],
                inline=False
            )
        
        if "risks" in info:
            embed.add_field(
                name="⚠️ Risks",
                value=info["risks"],
                inline=False
            )
        
        if "harm_reduction" in info:
            embed.add_field(
                name="🛡️ Harm Reduction",
                value=info["harm_reduction"],
                inline=False
            )
        
        if "emergency" in info:
            embed.add_field(
                name="🚨 Emergency Info",
                value=info["emergency"],
                inline=False
            )
        
        if "resources" in info:
            resources_text = "\n".join([f"• {resource}" for resource in info["resources"]])
            embed.add_field(
                name="📞 Resources",
                value=resources_text,
                inline=False
            )
        
        # Add source attribution
        if "source" in info:
            embed.set_footer(text=f"Source: {info['source']} | Educational purposes only")
        else:
            embed.set_footer(text="Educational information only - consult healthcare professionals")
        
        return embed
    
    async def close(self):
        """Close aiohttp session"""
        if self.session and not self.session.closed:
            await self.session.close()


# Global instance
drug_info_system = DrugInfoSystem()