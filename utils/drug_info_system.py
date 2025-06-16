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
    
    async def _search_drugbank_open(self, session: aiohttp.ClientSession, drug_name: str) -> Optional[Dict]:
        """Search DrugBank Open Data for comprehensive drug information"""
        try:
            # DrugBank provides extensive drug information through their API
            # Using their public search endpoint
            search_url = f"https://go.drugbank.com/unearth/q?searcher=drugs&query={urllib.parse.quote(drug_name)}"
            
            timeout = aiohttp.ClientTimeout(total=15)
            async with session.get(search_url, timeout=timeout) as response:
                if response.status == 200:
                    # This would require parsing the HTML response
                    # For now, return placeholder that indicates we tried
                    return {
                        "drugbank_attempted": True,
                        "drugbank_source": "DrugBank Open Data"
                    }
        except Exception as e:
            print(f"DrugBank search error: {e}")
            return None
    
    async def _search_openfda(self, session: aiohttp.ClientSession, drug_name: str) -> Optional[Dict]:
        """Search OpenFDA for drug label and safety information"""
        try:
            # OpenFDA provides drug labeling and adverse event data
            search_url = f"https://api.fda.gov/drug/label.json?search=openfda.brand_name:{urllib.parse.quote(drug_name)}&limit=1"
            
            timeout = aiohttp.ClientTimeout(total=15)
            async with session.get(search_url, timeout=timeout) as response:
                if response.status == 200:
                    data = await response.json()
                    if 'results' in data and len(data['results']) > 0:
                        result = data['results'][0]
                        return {
                            "fda_brand_name": result.get('openfda', {}).get('brand_name', ['Unknown'])[0] if result.get('openfda', {}).get('brand_name') else 'Unknown',
                            "fda_generic_name": result.get('openfda', {}).get('generic_name', ['Unknown'])[0] if result.get('openfda', {}).get('generic_name') else 'Unknown',
                            "fda_manufacturer": result.get('openfda', {}).get('manufacturer_name', ['Unknown'])[0] if result.get('openfda', {}).get('manufacturer_name') else 'Unknown',
                            "warnings": result.get('warnings', ['No warnings available'])[0] if result.get('warnings') else 'No warnings available',
                            "purpose": result.get('purpose', ['Purpose not specified'])[0] if result.get('purpose') else 'Purpose not specified',
                            "source": "OpenFDA"
                        }
        except Exception as e:
            print(f"OpenFDA search error: {e}")
            return None
    
    async def _search_chembl(self, session: aiohttp.ClientSession, drug_name: str) -> Optional[Dict]:
        """Search ChEMBL for bioactivity and target information"""
        try:
            # ChEMBL provides bioactivity data for drug compounds
            search_url = f"https://www.ebi.ac.uk/chembl/api/data/molecule/search?q={urllib.parse.quote(drug_name)}&format=json"
            
            timeout = aiohttp.ClientTimeout(total=15)
            async with session.get(search_url, timeout=timeout) as response:
                if response.status == 200:
                    data = await response.json()
                    if 'molecules' in data and len(data['molecules']) > 0:
                        molecule = data['molecules'][0]
                        return {
                            "chembl_id": molecule.get('molecule_chembl_id', 'Unknown'),
                            "max_phase": molecule.get('max_phase', 'Unknown'),
                            "therapeutic_flag": molecule.get('therapeutic_flag', False),
                            "molecule_type": molecule.get('molecule_type', 'Unknown'),
                            "source": "ChEMBL Database"
                        }
        except Exception as e:
            print(f"ChEMBL search error: {e}")
            return None
    
    def _get_comprehensive_harm_reduction_info(self, drug_name: str) -> Dict[str, Any]:
        """Provide educational harm reduction information"""
        
        # Comprehensive educational information for substances
        harm_reduction_db = {
            "alcohol": {
                "category": "Central Nervous System Depressant",
                "legal_status": "Legal (21+ in US)",
                "effects": "Euphoria, disinhibition, impaired coordination, sedation",
                "duration": "1-3 hours",
                "onset": "15-30 minutes",
                "peak": "30-90 minutes",
                "risks": "Addiction, liver damage, accidents, overdose, cognitive impairment",
                "addiction_potential": "High",
                "overdose_symptoms": "Confusion, vomiting, slow breathing, unconsciousness",
                "harm_reduction": [
                    "Drink water between alcoholic beverages",
                    "Eat before and during drinking",
                    "Know your limits and pace yourself",
                    "Never drink and drive",
                    "Avoid mixing with other depressants",
                    "Have a designated driver or ride service",
                    "Recognize signs of alcohol poisoning"
                ],
                "medical_uses": "Antiseptic (topical), occasional medical procedures",
                "emergency": "Call emergency services if someone is unconscious or has trouble breathing"
            },
            "caffeine": {
                "category": "Central Nervous System Stimulant",
                "legal_status": "Legal worldwide",
                "effects": "Increased alertness, energy, focus, mild euphoria",
                "duration": "3-5 hours",
                "onset": "15-45 minutes",
                "peak": "1-2 hours",
                "risks": "Dependence, anxiety, sleep disruption, heart palpitations",
                "addiction_potential": "Moderate",
                "overdose_symptoms": "Jitteriness, rapid heartbeat, nausea, headache",
                "harm_reduction": [
                    "Limit to 400mg per day (about 4 cups coffee)",
                    "Avoid late in the day to prevent sleep issues",
                    "Stay hydrated",
                    "Gradually reduce if stopping to avoid withdrawal",
                    "Monitor heart rate if sensitive",
                    "Avoid if pregnant or with heart conditions"
                ],
                "medical_uses": "Treatment for ADHD, asthma relief, headache relief",
                "emergency": "Seek help for chest pain or severe anxiety"
            },
            "nicotine": {
                "category": "Stimulant/Cholinergic Agonist",
                "legal_status": "Legal (18+ in most places)",
                "effects": "Mild stimulation, relaxation, focus, mood elevation",
                "duration": "30 minutes to 2 hours",
                "onset": "10-20 seconds (smoking), 5-10 minutes (other routes)",
                "peak": "5-10 minutes",
                "risks": "Highly addictive, cancer risk (smoking), cardiovascular disease",
                "addiction_potential": "Very High",
                "overdose_symptoms": "Nausea, vomiting, dizziness, rapid heartbeat",
                "harm_reduction": [
                    "Consider nicotine replacement therapy to quit",
                    "Avoid smoking - use patches, gum, or vaping if needed",
                    "Seek professional help for cessation",
                    "Be aware of addiction potential",
                    "Avoid during pregnancy",
                    "Start with low doses if using therapeutically"
                ],
                "medical_uses": "Smoking cessation therapy, cognitive enhancement research",
                "emergency": "Seek help for nicotine poisoning symptoms"
            },
            "cannabis": {
                "category": "Cannabinoid/Psychoactive",
                "legal_status": "Varies by jurisdiction (medical/recreational in some areas)",
                "effects": "Relaxation, altered perception, increased appetite, mood changes",
                "duration": "2-4 hours (smoking), 4-8 hours (edibles)",
                "onset": "Minutes (smoking), 30-120 minutes (edibles)",
                "peak": "30-60 minutes (smoking), 2-4 hours (edibles)",
                "risks": "Impaired driving, respiratory issues (smoking), dependency",
                "addiction_potential": "Low to Moderate",
                "overdose_symptoms": "Anxiety, paranoia, rapid heartbeat (rarely fatal)",
                "harm_reduction": [
                    "Start with low doses, especially with edibles",
                    "Avoid driving or operating machinery",
                    "Use in safe, comfortable environment",
                    "Avoid mixing with alcohol or other substances",
                    "Be aware of potency differences",
                    "Avoid if predisposed to mental health issues"
                ],
                "medical_uses": "Pain relief, epilepsy treatment, appetite stimulation",
                "emergency": "Seek help if experiencing panic or severe anxiety"
            },
            "ibuprofen": {
                "category": "NSAID (Nonsteroidal Anti-Inflammatory Drug)",
                "legal_status": "Over-the-counter medication",
                "effects": "Pain relief, fever reduction, anti-inflammatory",
                "duration": "4-6 hours",
                "onset": "30-60 minutes",
                "risks": "Stomach ulcers, kidney damage, heart problems with long-term use",
                "addiction_potential": "None",
                "harm_reduction": [
                    "Take with food to reduce stomach irritation",
                    "Don't exceed recommended dosage",
                    "Avoid if allergic to NSAIDs",
                    "Consult doctor for long-term use"
                ],
                "medical_uses": "Pain relief, fever reduction, inflammation treatment"
            },
            "acetaminophen": {
                "category": "Analgesic/Antipyretic",
                "legal_status": "Over-the-counter medication",
                "effects": "Pain relief, fever reduction",
                "duration": "4-6 hours",
                "onset": "30-60 minutes",
                "risks": "Liver damage with overdose or chronic use",
                "addiction_potential": "None",
                "harm_reduction": [
                    "Never exceed 4000mg per day",
                    "Avoid alcohol when taking",
                    "Check other medications for acetaminophen content",
                    "Seek immediate help if overdose suspected"
                ],
                "medical_uses": "Pain relief, fever reduction"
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
    
    def _get_drug_interactions(self, drug_name: str) -> Dict[str, Any]:
        """Provide drug interaction warnings"""
        
        interaction_db = {
            "alcohol": {
                "dangerous_combinations": [
                    "Benzodiazepines (Xanax, Valium) - EXTREMELY DANGEROUS",
                    "Opioids (prescription painkillers) - FATAL RISK",
                    "Sleep medications - Respiratory depression risk",
                    "Antihistamines - Increased sedation"
                ],
                "moderate_interactions": [
                    "Antibiotics - Reduced effectiveness",
                    "Blood thinners - Increased bleeding risk",
                    "Diabetes medications - Blood sugar changes"
                ]
            },
            "caffeine": {
                "dangerous_combinations": [
                    "MAO inhibitors - Hypertensive crisis risk",
                    "High doses with stimulants - Heart problems"
                ],
                "moderate_interactions": [
                    "Blood thinners - May increase bleeding time",
                    "Antibiotics (quinolones) - Increased caffeine effects",
                    "Birth control pills - Prolonged caffeine effects"
                ]
            },
            "nicotine": {
                "dangerous_combinations": [
                    "Blood thinners - Increased clotting risk",
                    "Insulin - May affect blood sugar"
                ],
                "moderate_interactions": [
                    "Antidepressants - May reduce effectiveness",
                    "Birth control - Increased cardiovascular risk",
                    "Caffeine - Increased stimulant effects"
                ]
            },
            "ibuprofen": {
                "dangerous_combinations": [
                    "Blood thinners (warfarin) - Increased bleeding risk",
                    "Lithium - Increased lithium levels",
                    "Methotrexate - Increased toxicity"
                ],
                "moderate_interactions": [
                    "ACE inhibitors - Reduced blood pressure control",
                    "Diuretics - Reduced effectiveness",
                    "Alcohol - Increased stomach irritation"
                ]
            },
            "acetaminophen": {
                "dangerous_combinations": [
                    "Alcohol - SEVERE liver damage risk",
                    "Warfarin - Increased bleeding risk"
                ],
                "moderate_interactions": [
                    "Phenytoin - Increased liver toxicity risk",
                    "Isoniazid - Increased hepatotoxicity"
                ]
            }
        }
        
        drug_lower = drug_name.lower()
        if drug_lower in interaction_db:
            return {
                "interactions": interaction_db[drug_lower],
                "general_warning": "Always inform healthcare providers of all substances used",
                "note": "This is not a complete list - consult medical professionals"
            }
        
        return {
            "general_interactions": [
                "Always inform doctors of all medications and substances",
                "Check with pharmacist before combining substances",
                "Be especially careful with prescription medications",
                "Avoid alcohol with most medications"
            ],
            "warning": "Substance interactions can be dangerous or fatal"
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
        
        # Add FDA information if available
        if "fda_brand_name" in info:
            fda_info = f"**Brand:** {info['fda_brand_name']}\n**Generic:** {info['fda_generic_name']}\n**Manufacturer:** {info['fda_manufacturer']}"
            embed.add_field(
                name="🏥 FDA Information",
                value=fda_info,
                inline=False
            )
        
        if "category" in info:
            embed.add_field(
                name="📋 Category",
                value=info["category"],
                inline=True
            )
        
        if "legal_status" in info:
            embed.add_field(
                name="⚖️ Legal Status",
                value=info["legal_status"],
                inline=True
            )
        
        if "addiction_potential" in info:
            embed.add_field(
                name="🎯 Addiction Potential",
                value=info["addiction_potential"],
                inline=True
            )
        
        if "effects" in info:
            embed.add_field(
                name="⚡ Effects",
                value=info["effects"],
                inline=False
            )
        
        # Add timing information
        timing_info = []
        if "onset" in info:
            timing_info.append(f"**Onset:** {info['onset']}")
        if "peak" in info:
            timing_info.append(f"**Peak:** {info['peak']}")
        if "duration" in info:
            timing_info.append(f"**Duration:** {info['duration']}")
        
        if timing_info:
            embed.add_field(
                name="⏱️ Timing",
                value="\n".join(timing_info),
                inline=True
            )
        
        if "risks" in info:
            embed.add_field(
                name="⚠️ Health Risks",
                value=info["risks"],
                inline=False
            )
        
        if "overdose_symptoms" in info:
            embed.add_field(
                name="🆘 Overdose Symptoms",
                value=info["overdose_symptoms"],
                inline=False
            )
        
        # Add harm reduction as a formatted list
        if "harm_reduction" in info:
            if isinstance(info["harm_reduction"], list):
                harm_reduction_text = "\n".join([f"• {tip}" for tip in info["harm_reduction"]])
            else:
                harm_reduction_text = info["harm_reduction"]
            
            embed.add_field(
                name="🛡️ Harm Reduction Tips",
                value=harm_reduction_text,
                inline=False
            )
        
        if "medical_uses" in info:
            embed.add_field(
                name="⚕️ Medical Uses",
                value=info["medical_uses"],
                inline=False
            )
        
        # Add drug interactions if available
        if "interactions" in info:
            interactions = info["interactions"]
            if "dangerous_combinations" in interactions:
                dangerous_text = "\n".join([f"• {combo}" for combo in interactions["dangerous_combinations"]])
                embed.add_field(
                    name="🚫 Dangerous Combinations",
                    value=dangerous_text,
                    inline=False
                )
            
            if "moderate_interactions" in interactions:
                moderate_text = "\n".join([f"• {combo}" for combo in interactions["moderate_interactions"]])
                embed.add_field(
                    name="⚠️ Moderate Interactions",
                    value=moderate_text,
                    inline=False
                )
        
        # Add general interaction warnings
        if "general_interactions" in info:
            general_text = "\n".join([f"• {warning}" for warning in info["general_interactions"]])
            embed.add_field(
                name="ℹ️ General Safety",
                value=general_text,
                inline=False
            )
        
        if "emergency" in info:
            embed.add_field(
                name="🚨 Emergency Information",
                value=info["emergency"],
                inline=False
            )
        
        # Add emergency resources
        emergency_resources = []
        if "emergency_resources" in info:
            emergency_resources.extend(info["emergency_resources"])
        elif "resources" in info:
            emergency_resources.extend(info["resources"])
        else:
            emergency_resources = [
                "SAMHSA National Helpline: 1-800-662-4357",
                "Crisis Text Line: Text HOME to 741741",
                "Poison Control: 1-800-222-1222",
                "Emergency Services: 911 (US)"
            ]
        
        resources_text = "\n".join([f"• {resource}" for resource in emergency_resources])
        embed.add_field(
            name="📞 Emergency Resources",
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