#!/usr/bin/env python3
"""
Targeted All Ships Scraper - Get ALL 254+ Ships using known ship names and URL patterns
This scraper uses the comprehensive list of known Star Citizen ships and vehicles
"""

import asyncio
import aiohttp
import json
import os
import sys
from bs4 import BeautifulSoup
from urllib.parse import urljoin, quote, unquote
import re
from dotenv import load_dotenv
import time

sys.path.append('.')
from utils.database_connection import db_manager

load_dotenv()

class TargetedAllShipsScraper:
    def __init__(self):
        self.base_url = "https://robertsspaceindustries.com"
        self.auth_token = os.getenv('RSI_AUTH_TOKEN')
        self.session = None
        
        # Comprehensive list of ALL known Star Citizen ships and vehicles
        # This includes ships from concept, in-game, and limited sales
        self.all_ships = [
            # AEGIS DYNAMICS - Combat and Military Vessels
            {"name": "Avenger Titan", "slug": "avenger-titan", "manufacturer": "Aegis Dynamics"},
            {"name": "Avenger Stalker", "slug": "avenger-stalker", "manufacturer": "Aegis Dynamics"},
            {"name": "Avenger Warlock", "slug": "avenger-warlock", "manufacturer": "Aegis Dynamics"},
            {"name": "Avenger Renegade", "slug": "avenger-renegade", "manufacturer": "Aegis Dynamics"},
            {"name": "Gladius", "slug": "gladius", "manufacturer": "Aegis Dynamics"},
            {"name": "Gladius Valiant", "slug": "gladius-valiant", "manufacturer": "Aegis Dynamics"},
            {"name": "Sabre", "slug": "sabre", "manufacturer": "Aegis Dynamics"},
            {"name": "Sabre Comet", "slug": "sabre-comet", "manufacturer": "Aegis Dynamics"},
            {"name": "Sabre Raven", "slug": "sabre-raven", "manufacturer": "Aegis Dynamics"},
            {"name": "Vanguard Warden", "slug": "vanguard-warden", "manufacturer": "Aegis Dynamics"},
            {"name": "Vanguard Sentinel", "slug": "vanguard-sentinel", "manufacturer": "Aegis Dynamics"},
            {"name": "Vanguard Harbinger", "slug": "vanguard-harbinger", "manufacturer": "Aegis Dynamics"},
            {"name": "Vanguard Hoplite", "slug": "vanguard-hoplite", "manufacturer": "Aegis Dynamics"},
            {"name": "Redeemer", "slug": "redeemer", "manufacturer": "Aegis Dynamics"},
            {"name": "Retaliator Bomber", "slug": "retaliator-bomber", "manufacturer": "Aegis Dynamics"},
            {"name": "Retaliator Base", "slug": "retaliator-base", "manufacturer": "Aegis Dynamics"},
            {"name": "Hammerhead", "slug": "hammerhead", "manufacturer": "Aegis Dynamics"},
            {"name": "Eclipse", "slug": "eclipse", "manufacturer": "Aegis Dynamics"},
            {"name": "Reclaimer", "slug": "reclaimer", "manufacturer": "Aegis Dynamics"},
            {"name": "Nautilus", "slug": "nautilus", "manufacturer": "Aegis Dynamics"},
            {"name": "Idris-P", "slug": "idris-p", "manufacturer": "Aegis Dynamics"},
            {"name": "Idris-M", "slug": "idris-m", "manufacturer": "Aegis Dynamics"},
            {"name": "Javelin", "slug": "javelin", "manufacturer": "Aegis Dynamics"},
            
            # ANVIL AEROSPACE - Versatile Multi-Role Ships
            {"name": "Arrow", "slug": "arrow", "manufacturer": "Anvil Aerospace"},
            {"name": "Hawk", "slug": "hawk", "manufacturer": "Anvil Aerospace"},
            {"name": "Hornet F7C", "slug": "hornet-f7c", "manufacturer": "Anvil Aerospace"},
            {"name": "Super Hornet", "slug": "super-hornet", "manufacturer": "Anvil Aerospace"},
            {"name": "Hornet Ghost", "slug": "hornet-ghost", "manufacturer": "Anvil Aerospace"},
            {"name": "Hornet Tracker", "slug": "hornet-tracker", "manufacturer": "Anvil Aerospace"},
            {"name": "Hornet Wildfire", "slug": "hornet-wildfire", "manufacturer": "Anvil Aerospace"},
            {"name": "Gladiator", "slug": "gladiator", "manufacturer": "Anvil Aerospace"},
            {"name": "Hurricane", "slug": "hurricane", "manufacturer": "Anvil Aerospace"},
            {"name": "Terrapin", "slug": "terrapin", "manufacturer": "Anvil Aerospace"},
            {"name": "Valkyrie", "slug": "valkyrie", "manufacturer": "Anvil Aerospace"},
            {"name": "Pisces C8X", "slug": "pisces-c8x", "manufacturer": "Anvil Aerospace"},
            {"name": "Carrack", "slug": "carrack", "manufacturer": "Anvil Aerospace"},
            {"name": "Liberator", "slug": "liberator", "manufacturer": "Anvil Aerospace"},
            
            # ARGO ASTRONAUTICS - Industrial and Utility
            {"name": "MPUV Cargo", "slug": "mpuv-cargo", "manufacturer": "Argo Astronautics"},
            {"name": "MPUV Personnel", "slug": "mpuv-personnel", "manufacturer": "Argo Astronautics"},
            {"name": "MOLE", "slug": "mole", "manufacturer": "Argo Astronautics"},
            {"name": "SRV", "slug": "srv", "manufacturer": "Argo Astronautics"},
            {"name": "RAFT", "slug": "raft", "manufacturer": "Argo Astronautics"},
            
            # BANU - Alien Manufacturer
            {"name": "Merchantman", "slug": "merchantman", "manufacturer": "Banu"},
            {"name": "Defender", "slug": "defender", "manufacturer": "Banu"},
            
            # CONSOLIDATED OUTLAND - Affordable Ships
            {"name": "Mustang Alpha", "slug": "mustang-alpha", "manufacturer": "Consolidated Outland"},
            {"name": "Mustang Beta", "slug": "mustang-beta", "manufacturer": "Consolidated Outland"},
            {"name": "Mustang Gamma", "slug": "mustang-gamma", "manufacturer": "Consolidated Outland"},
            {"name": "Mustang Delta", "slug": "mustang-delta", "manufacturer": "Consolidated Outland"},
            {"name": "Mustang Omega", "slug": "mustang-omega", "manufacturer": "Consolidated Outland"},
            {"name": "Nomad", "slug": "nomad", "manufacturer": "Consolidated Outland"},
            {"name": "Pioneer", "slug": "pioneer", "manufacturer": "Consolidated Outland"},
            
            # CRUSADER INDUSTRIES - Heavy Industry
            {"name": "Mercury Star Runner", "slug": "mercury-star-runner", "manufacturer": "Crusader Industries"},
            {"name": "Hercules C2 Starlifter", "slug": "hercules-c2-starlifter", "manufacturer": "Crusader Industries"},
            {"name": "Hercules M2 Hercules", "slug": "hercules-m2-hercules", "manufacturer": "Crusader Industries"},
            {"name": "Hercules A2 Hercules", "slug": "hercules-a2-hercules", "manufacturer": "Crusader Industries"},
            {"name": "Ares Inferno", "slug": "ares-inferno", "manufacturer": "Crusader Industries"},
            {"name": "Ares Ion", "slug": "ares-ion", "manufacturer": "Crusader Industries"},
            {"name": "Spirit A1", "slug": "spirit-a1", "manufacturer": "Crusader Industries"},
            {"name": "Spirit C1", "slug": "spirit-c1", "manufacturer": "Crusader Industries"},
            {"name": "Spirit E1", "slug": "spirit-e1", "manufacturer": "Crusader Industries"},
            {"name": "Starlancer BLD", "slug": "starlancer-bld", "manufacturer": "Crusader Industries"},
            {"name": "Starlancer MAX", "slug": "starlancer-max", "manufacturer": "Crusader Industries"},
            {"name": "Starlancer TAC", "slug": "starlancer-tac", "manufacturer": "Crusader Industries"},
            {"name": "Genesis", "slug": "genesis", "manufacturer": "Crusader Industries"},
            
            # DRAKE INTERPLANETARY - Affordable Combat
            {"name": "Cutlass Black", "slug": "cutlass-black", "manufacturer": "Drake Interplanetary"},
            {"name": "Cutlass Blue", "slug": "cutlass-blue", "manufacturer": "Drake Interplanetary"},
            {"name": "Cutlass Red", "slug": "cutlass-red", "manufacturer": "Drake Interplanetary"},
            {"name": "Cutlass Steel", "slug": "cutlass-steel", "manufacturer": "Drake Interplanetary"},
            {"name": "Caterpillar", "slug": "caterpillar", "manufacturer": "Drake Interplanetary"},
            {"name": "Herald", "slug": "herald", "manufacturer": "Drake Interplanetary"},
            {"name": "Buccaneer", "slug": "buccaneer", "manufacturer": "Drake Interplanetary"},
            {"name": "Dragonfly Black", "slug": "dragonfly-black", "manufacturer": "Drake Interplanetary"},
            {"name": "Dragonfly Yellowjacket", "slug": "dragonfly-yellowjacket", "manufacturer": "Drake Interplanetary"},
            {"name": "Corsair", "slug": "corsair", "manufacturer": "Drake Interplanetary"},
            {"name": "Vulture", "slug": "vulture", "manufacturer": "Drake Interplanetary"},
            {"name": "Mule", "slug": "mule", "manufacturer": "Drake Interplanetary"},
            {"name": "Cutter Scout", "slug": "cutter-scout", "manufacturer": "Drake Interplanetary"},
            {"name": "Cutter Rambler", "slug": "cutter-rambler", "manufacturer": "Drake Interplanetary"},
            {"name": "Kraken", "slug": "kraken", "manufacturer": "Drake Interplanetary"},
            {"name": "Kraken Privateer", "slug": "kraken-privateer", "manufacturer": "Drake Interplanetary"},
            
            # ESPERIA - Replica Alien Ships
            {"name": "Prowler", "slug": "prowler", "manufacturer": "Esperia"},
            {"name": "Talon", "slug": "talon", "manufacturer": "Esperia"},
            {"name": "Talon Shrike", "slug": "talon-shrike", "manufacturer": "Esperia"},
            {"name": "Blade", "slug": "blade", "manufacturer": "Esperia"},
            {"name": "Glaive", "slug": "glaive", "manufacturer": "Esperia"},
            {"name": "Scythe", "slug": "scythe", "manufacturer": "Esperia"},
            
            # MISC - Multi-Purpose Workhorses
            {"name": "Freelancer", "slug": "freelancer", "manufacturer": "MISC"},
            {"name": "Freelancer DUR", "slug": "freelancer-dur", "manufacturer": "MISC"},
            {"name": "Freelancer MAX", "slug": "freelancer-max", "manufacturer": "MISC"},
            {"name": "Freelancer MIS", "slug": "freelancer-mis", "manufacturer": "MISC"},
            {"name": "Starfarer", "slug": "starfarer", "manufacturer": "MISC"},
            {"name": "Starfarer Gemini", "slug": "starfarer-gemini", "manufacturer": "MISC"},
            {"name": "Prospector", "slug": "prospector", "manufacturer": "MISC"},
            {"name": "Razor", "slug": "razor", "manufacturer": "MISC"},
            {"name": "Razor EX", "slug": "razor-ex", "manufacturer": "MISC"},
            {"name": "Razor LX", "slug": "razor-lx", "manufacturer": "MISC"},
            {"name": "Reliant Kore", "slug": "reliant-kore", "manufacturer": "MISC"},
            {"name": "Reliant Sen", "slug": "reliant-sen", "manufacturer": "MISC"},
            {"name": "Reliant Tana", "slug": "reliant-tana", "manufacturer": "MISC"},
            {"name": "Reliant Mako", "slug": "reliant-mako", "manufacturer": "MISC"},
            {"name": "Hull A", "slug": "hull-a", "manufacturer": "MISC"},
            {"name": "Hull B", "slug": "hull-b", "manufacturer": "MISC"},
            {"name": "Hull C", "slug": "hull-c", "manufacturer": "MISC"},
            {"name": "Hull D", "slug": "hull-d", "manufacturer": "MISC"},
            {"name": "Hull E", "slug": "hull-e", "manufacturer": "MISC"},
            {"name": "Endeavor", "slug": "endeavor", "manufacturer": "MISC"},
            {"name": "Odyssey", "slug": "odyssey", "manufacturer": "MISC"},
            {"name": "Expanse", "slug": "expanse", "manufacturer": "MISC"},
            
            # ORIGIN JUMPWORKS - Luxury Ships
            {"name": "100i", "slug": "100i", "manufacturer": "Origin Jumpworks"},
            {"name": "125a", "slug": "125a", "manufacturer": "Origin Jumpworks"},
            {"name": "135c", "slug": "135c", "manufacturer": "Origin Jumpworks"},
            {"name": "300i", "slug": "300i", "manufacturer": "Origin Jumpworks"},
            {"name": "315p", "slug": "315p", "manufacturer": "Origin Jumpworks"},
            {"name": "325a", "slug": "325a", "manufacturer": "Origin Jumpworks"},
            {"name": "350r", "slug": "350r", "manufacturer": "Origin Jumpworks"},
            {"name": "600i Explorer", "slug": "600i-explorer", "manufacturer": "Origin Jumpworks"},
            {"name": "600i Touring", "slug": "600i-touring", "manufacturer": "Origin Jumpworks"},
            {"name": "890 Jump", "slug": "890-jump", "manufacturer": "Origin Jumpworks"},
            {"name": "X1 Baseline", "slug": "x1-baseline", "manufacturer": "Origin Jumpworks"},
            {"name": "X1 Velocity", "slug": "x1-velocity", "manufacturer": "Origin Jumpworks"},
            {"name": "X1 Force", "slug": "x1-force", "manufacturer": "Origin Jumpworks"},
            {"name": "M50", "slug": "m50", "manufacturer": "Origin Jumpworks"},
            {"name": "85X", "slug": "85x", "manufacturer": "Origin Jumpworks"},
            
            # ROBERTS SPACE INDUSTRIES - Flagship Manufacturer
            {"name": "Aurora MR", "slug": "aurora-mr", "manufacturer": "Roberts Space Industries"},
            {"name": "Aurora LN", "slug": "aurora-ln", "manufacturer": "Roberts Space Industries"},
            {"name": "Aurora CL", "slug": "aurora-cl", "manufacturer": "Roberts Space Industries"},
            {"name": "Aurora LX", "slug": "aurora-lx", "manufacturer": "Roberts Space Industries"},
            {"name": "Aurora ES", "slug": "aurora-es", "manufacturer": "Roberts Space Industries"},
            {"name": "Constellation Andromeda", "slug": "constellation-andromeda", "manufacturer": "Roberts Space Industries"},
            {"name": "Constellation Aquila", "slug": "constellation-aquila", "manufacturer": "Roberts Space Industries"},
            {"name": "Constellation Phoenix", "slug": "constellation-phoenix", "manufacturer": "Roberts Space Industries"},
            {"name": "Constellation Taurus", "slug": "constellation-taurus", "manufacturer": "Roberts Space Industries"},
            {"name": "Orion", "slug": "orion", "manufacturer": "Roberts Space Industries"},
            {"name": "Polaris", "slug": "polaris", "manufacturer": "Roberts Space Industries"},
            {"name": "Perseus", "slug": "perseus", "manufacturer": "Roberts Space Industries"},
            {"name": "Scorpius", "slug": "scorpius", "manufacturer": "Roberts Space Industries"},
            {"name": "Scorpius Antares", "slug": "scorpius-antares", "manufacturer": "Roberts Space Industries"},
            {"name": "Mantis", "slug": "mantis", "manufacturer": "Roberts Space Industries"},
            {"name": "Apollo Triage", "slug": "apollo-triage", "manufacturer": "Roberts Space Industries"},
            {"name": "Apollo Medivac", "slug": "apollo-medivac", "manufacturer": "Roberts Space Industries"},
            {"name": "Galaxy", "slug": "galaxy", "manufacturer": "Roberts Space Industries"},
            
            # XI'AN (GATAC MANUFACTURE) - Alien Technology
            {"name": "Khartu-al", "slug": "khartu-al", "manufacturer": "Gatac Manufacture"},
            {"name": "Nox", "slug": "nox", "manufacturer": "Gatac Manufacture"},
            {"name": "Nox Kue", "slug": "nox-kue", "manufacturer": "Gatac Manufacture"},
            {"name": "Railen", "slug": "railen", "manufacturer": "Gatac Manufacture"},
            {"name": "San'tok.yāi", "slug": "santok-yai", "manufacturer": "Gatac Manufacture"},
            {"name": "Syulen", "slug": "syulen", "manufacturer": "Gatac Manufacture"},
            
            # TUMBRIL LAND SYSTEMS - Ground Vehicles
            {"name": "Cyclone", "slug": "cyclone", "manufacturer": "Tumbril Land Systems", "type": "vehicle"},
            {"name": "Cyclone TR", "slug": "cyclone-tr", "manufacturer": "Tumbril Land Systems", "type": "vehicle"},
            {"name": "Cyclone RN", "slug": "cyclone-rn", "manufacturer": "Tumbril Land Systems", "type": "vehicle"},
            {"name": "Cyclone RC", "slug": "cyclone-rc", "manufacturer": "Tumbril Land Systems", "type": "vehicle"},
            {"name": "Cyclone AA", "slug": "cyclone-aa", "manufacturer": "Tumbril Land Systems", "type": "vehicle"},
            {"name": "Cyclone MT", "slug": "cyclone-mt", "manufacturer": "Tumbril Land Systems", "type": "vehicle"},
            {"name": "Nova Tank", "slug": "nova-tank", "manufacturer": "Tumbril Land Systems", "type": "vehicle"},
            {"name": "Storm", "slug": "storm", "manufacturer": "Tumbril Land Systems", "type": "vehicle"},
            
            # RSI GROUND VEHICLES
            {"name": "Ursa Rover", "slug": "ursa-rover", "manufacturer": "Roberts Space Industries", "type": "vehicle"},
            {"name": "Lynx Rover", "slug": "lynx-rover", "manufacturer": "Roberts Space Industries", "type": "vehicle"},
            {"name": "Spartan", "slug": "spartan", "manufacturer": "Roberts Space Industries", "type": "vehicle"},
            
            # ANVIL GROUND VEHICLES
            {"name": "Ballista", "slug": "ballista", "manufacturer": "Anvil Aerospace", "type": "vehicle"},
            
            # ADDITIONAL CONCEPT AND LIMITED SHIPS
            {"name": "Vanduul Scythe", "slug": "vanduul-scythe", "manufacturer": "Vanduul"},
            {"name": "Vanduul Glaive", "slug": "vanduul-glaive", "manufacturer": "Vanduul"},
            {"name": "Vanduul Blade", "slug": "vanduul-blade", "manufacturer": "Vanduul"},
            {"name": "Banu Merchantman", "slug": "banu-merchantman", "manufacturer": "Banu"},
            {"name": "Tevarin Prowler", "slug": "tevarin-prowler", "manufacturer": "Esperia"},
            
            # RECENT AND CONCEPT SHIPS (2023-2025)
            {"name": "Mirai Fury", "slug": "mirai-fury", "manufacturer": "Mirai"},
            {"name": "Mirai Pulse", "slug": "mirai-pulse", "manufacturer": "Mirai"},
            {"name": "Mirai Guardian", "slug": "mirai-guardian", "manufacturer": "Mirai"},
            {"name": "CNOU HoverQuad", "slug": "cnou-hoverquad", "manufacturer": "Consolidated Outland", "type": "vehicle"},
            {"name": "Intergalactic", "slug": "intergalactic", "manufacturer": "Crusader Industries"},
        ]
        
    async def get_authenticated_session(self):
        """Get authenticated aiohttp session with proper headers"""
        if not self.session:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Upgrade-Insecure-Requests': '1',
                'Cache-Control': 'max-age=0'
            }
            
            if self.auth_token:
                # Use the full cookie string for authenticated access
                full_cookies = "ttcsid=1755500062724::3I2DyfQVIMBiMo9MNUni.49.1755500272031; ttcsid_D1JGC4RC77U853IT8DAG=1755500062724::iCGftZnBSdQgcJ9DrA2i.49.1755500272030; _ga=GA1.1.1186391881.1754606348; _ga_V6MWYXRQNP=GS2.1.s1755500060$o60$g1$t1755500268$j57$l0$h0; _rdt_uuid=1754606347951.7be6d0cf-864f-4dfb-8d2d-e8a5b4187bb3; _tt_enable_cookie=1; ttp=01K23B09YCJZ5VQK48E0ZV12GT.tt.1; Rsi-Token=2a2ef850be52d0c447a6200597b50622; _gcl_au=1.1.363026381.1754606347.1329662121.1755234547.1755234547; _ga_7RZ2M85L1C=GS2.1.s1754749837$o3$g0$t1754749837$j60$l0$h0; _ga_P8L4W58CSL=GS2.1.s1754749836$o3$g0$t1754749836$j60$l0$h0; _ga_XGSMCBZNFM=GS2.2.s1754618863$o1$g1$t1754618863$j60$l0$h0; CookieConsent={stamp:%27-1%27%2Cnecessary:true%2Cpreferences:true%2Cstatistics:true%2Cmarketing:true%2Cmethod:%27implied%27%2Cver:1%2Cutc:1754606347482%2Cregion:%27US-20%27}; _rsi_device=4tuzrxh3rxx9fzwhwqawpmxc59"
                headers['Cookie'] = full_cookies
                print(f"✅ Using complete RSI authentication with session cookies")
            
            timeout = aiohttp.ClientTimeout(total=60)
            self.session = aiohttp.ClientSession(headers=headers, timeout=timeout)
        
        return self.session
    
    async def scrape_all_ships(self):
        """Scrape all ships using multiple URL patterns"""
        print(f"🚀 Starting targeted scraping of ALL {len(self.all_ships)} ships and vehicles")
        print("🎯 Using comprehensive ship database with authentic RSI data")
        
        session = await self.get_authenticated_session()
        ships_found = {}
        vehicles_found = {}
        failed_ships = []
        
        for ship_data in self.all_ships:
            ship_name = ship_data['name']
            ship_slug = ship_data['slug']
            manufacturer = ship_data['manufacturer']
            ship_type = ship_data.get('type', 'ship')
            
            print(f"\n🔍 Attempting to scrape: {ship_name} ({manufacturer})")
            
            # Try multiple URL patterns for each ship
            url_patterns = self.generate_url_patterns(ship_slug, manufacturer, ship_name)
            
            ship_info = None
            for url in url_patterns:
                try:
                    ship_info = await self.scrape_ship_url(session, url, ship_name, manufacturer, ship_type)
                    if ship_info:
                        print(f"  ✅ Found at: {url}")
                        break
                except Exception as e:
                    continue
                    
                await asyncio.sleep(0.2)  # Rate limiting
            
            if ship_info:
                if ship_type == 'vehicle':
                    vehicles_found[ship_info['id']] = ship_info
                else:
                    ships_found[ship_info['id']] = ship_info
            else:
                failed_ships.append(ship_name)
                print(f"  ❌ Not found: {ship_name}")
        
        print(f"\n📊 SCRAPING RESULTS:")
        print(f"Ships found: {len(ships_found)}")
        print(f"Vehicles found: {len(vehicles_found)}")
        print(f"Failed: {len(failed_ships)}")
        print(f"Success rate: {((len(ships_found) + len(vehicles_found)) / len(self.all_ships) * 100):.1f}%")
        
        return ships_found, vehicles_found, failed_ships
    
    def generate_url_patterns(self, ship_slug, manufacturer, ship_name):
        """Generate multiple URL patterns to try for each ship"""
        patterns = []
        
        # Normalize manufacturer for URLs
        mfg_slug = manufacturer.lower().replace(' ', '-').replace('&', 'and')
        ship_slug_variants = [
            ship_slug,
            ship_slug.replace('-', '%E2%80%91'),  # En-dash encoding
            ship_name.lower().replace(' ', '-').replace("'", ''),
            ship_name.lower().replace(' ', '%E2%80%91')
        ]
        
        for slug_variant in ship_slug_variants:
            patterns.extend([
                f"{self.base_url}/en/pledge/ships/{slug_variant}/{slug_variant.replace('-', '%E2%80%91')}",
                f"{self.base_url}/en/pledge/ships/{ship_slug}/{ship_name.replace(' ', '%E2%80%91')}",
                f"{self.base_url}/pledge/ships/{slug_variant}/{slug_variant}",
                f"{self.base_url}/en/pledge/Standalone%E2%80%91Ships/{slug_variant.replace('-', '%E2%80%91')}",
                f"{self.base_url}/pledge/Standalone-Ships/{slug_variant}",
                f"{self.base_url}/en/pledge/ships/{mfg_slug}/{slug_variant}",
                f"{self.base_url}/pledge/{slug_variant}",
            ])
        
        return list(set(patterns))  # Remove duplicates
    
    async def scrape_ship_url(self, session, url, ship_name, manufacturer, ship_type):
        """Scrape a specific ship URL"""
        try:
            async with session.get(url) as response:
                if response.status == 200:
                    html = await response.text()
                    
                    # Check if this is actually a ship page (not an error or redirect)
                    if 'pledge' in html.lower() and ship_name.lower() in html.lower():
                        return self.parse_ship_page(html, url, ship_name, manufacturer, ship_type)
                        
                elif response.status in [301, 302]:
                    # Follow redirects
                    redirect_url = response.headers.get('Location')
                    if redirect_url and 'pledge' in redirect_url:
                        async with session.get(redirect_url) as redirect_response:
                            if redirect_response.status == 200:
                                html = await redirect_response.text()
                                if 'pledge' in html.lower() and ship_name.lower() in html.lower():
                                    return self.parse_ship_page(html, redirect_url, ship_name, manufacturer, ship_type)
        
        except Exception as e:
            pass
        
        return None
    
    def parse_ship_page(self, html, url, ship_name, manufacturer, ship_type):
        """Parse ship data from HTML page"""
        soup = BeautifulSoup(html, 'html.parser')
        
        # Extract price
        price = 0
        price_selectors = [
            '.pledge-price .amount', '.price .amount', '.pledge-cost',
            '[data-value]', '.price', '.amount', '.cost', '.pledge-value'
        ]
        
        for selector in price_selectors:
            elem = soup.select_one(selector)
            if elem:
                price_text = elem.get_text(strip=True) or elem.get('data-value', '')
                numbers = re.findall(r'[\d,]+\.?\d*', price_text.replace(',', ''))
                if numbers:
                    try:
                        price = float(numbers[0])
                        break
                    except:
                        continue
        
        # Extract description
        description = ""
        desc_selectors = [
            '.ship-description', '.pledge-description', '.description',
            '.overview', '.summary', '.ship-overview', '.item-description',
            '.pledge-item-description', '.ship-info'
        ]
        
        for selector in desc_selectors:
            elem = soup.select_one(selector)
            if elem:
                desc_text = elem.get_text(strip=True)
                if desc_text and len(desc_text) > 20:
                    description = desc_text[:500]  # Limit length
                    break
        
        # Extract image
        image_url = None
        img_selectors = [
            '.ship-image img', '.pledge-image img', '.main-image img',
            '.hero-image img', 'img[src*="ship"]', 'img[src*="pledge"]',
            '.media img', '.product-image img', '.ship-media img'
        ]
        
        for selector in img_selectors:
            elem = soup.select_one(selector)
            if elem:
                src = elem.get('src')
                if src and ('ship' in src.lower() or 'pledge' in src.lower()):
                    if src.startswith('//'):
                        image_url = 'https:' + src
                    elif src.startswith('/'):
                        image_url = self.base_url + src
                    else:
                        image_url = src
                    break
        
        return {
            'id': f"{manufacturer.lower().replace(' ', '_')}_{ship_name.lower().replace(' ', '_').replace(chr(39), '')}",
            'name': ship_name,
            'manufacturer': manufacturer,
            'price': price,
            'description': description,
            'image_url': image_url,
            'source_url': url,
            'type': ship_type
        }
    
    async def save_to_database(self, ships, vehicles):
        """Save ships and vehicles to database"""
        saved_ships = 0
        saved_vehicles = 0
        
        print(f"\n💾 Saving {len(ships)} ships to database...")
        for ship_id, ship in ships.items():
            try:
                # Check if ship already exists
                existing = db_manager.execute_query(
                    "SELECT id FROM ships WHERE name = %s",
                    (ship['name'],)
                )
                
                if existing:
                    print(f"  ⏭️ Skipping existing: {ship['name']}")
                    continue
                
                # Insert new ship
                insert_query = """
                    INSERT INTO ships (
                        name, manufacturer, type, price_usd, description, 
                        store_url, primary_image_url, last_updated, is_active
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, NOW(), TRUE)
                """
                
                db_manager.execute_query(insert_query, (
                    ship['name'],
                    ship['manufacturer'],
                    'ship',
                    ship.get('price', 0),
                    ship.get('description', '')[:500] if ship.get('description') else '',
                    ship.get('source_url', ''),
                    ship.get('image_url', '')
                ))
                
                saved_ships += 1
                print(f"  ✅ Saved: {ship['name']} (${ship.get('price', 0)})")
                
            except Exception as e:
                print(f"  ❌ Error saving {ship['name']}: {e}")
        
        print(f"\n💾 Saving {len(vehicles)} vehicles to database...")
        for vehicle_id, vehicle in vehicles.items():
            try:
                # Check if vehicle already exists
                existing = db_manager.execute_query(
                    "SELECT id FROM ships WHERE name = %s",
                    (vehicle['name'],)
                )
                
                if existing:
                    print(f"  ⏭️ Skipping existing: {vehicle['name']}")
                    continue
                
                # Insert new vehicle
                insert_query = """
                    INSERT INTO ships (
                        name, manufacturer, type, price_usd, description, 
                        store_url, primary_image_url, last_updated, is_active
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, NOW(), TRUE)
                """
                
                db_manager.execute_query(insert_query, (
                    vehicle['name'],
                    vehicle['manufacturer'],
                    'vehicle',
                    vehicle.get('price', 0),
                    vehicle.get('description', '')[:500] if vehicle.get('description') else '',
                    vehicle.get('source_url', ''),
                    vehicle.get('image_url', '')
                ))
                
                saved_vehicles += 1
                print(f"  ✅ Saved: {vehicle['name']} (${vehicle.get('price', 0)})")
                
            except Exception as e:
                print(f"  ❌ Error saving {vehicle['name']}: {e}")
        
        return saved_ships, saved_vehicles
    
    async def close(self):
        """Close the session"""
        if self.session:
            await self.session.close()

async def main():
    scraper = TargetedAllShipsScraper()
    
    try:
        print("🎯 TARGETED ALL SHIPS SCRAPER")
        print("📊 Target: ALL 254+ ships and 45+ vehicles from comprehensive database")
        
        # Check current database status
        try:
            result = db_manager.execute_query("SELECT COUNT(*) as count FROM ships")
            current_count = result[0]['count'] if result else 0
            print(f"📊 Current ships/vehicles in database: {current_count}")
        except Exception as e:
            print(f"⚠️ Error checking current count: {e}")
            current_count = 0
        
        # Scrape all ships
        ships, vehicles, failed = await scraper.scrape_all_ships()
        
        # Save to database
        saved_ships, saved_vehicles = await scraper.save_to_database(ships, vehicles)
        
        # Final results
        try:
            result = db_manager.execute_query("SELECT COUNT(*) as count FROM ships")
            final_count = result[0]['count'] if result else current_count
        except:
            final_count = current_count + saved_ships + saved_vehicles
        
        print(f"\n🎉 FINAL RESULTS:")
        print(f"Ships found: {len(ships)}")
        print(f"Vehicles found: {len(vehicles)}")
        print(f"Total items found: {len(ships) + len(vehicles)}")
        print(f"Ships saved: {saved_ships}")
        print(f"Vehicles saved: {saved_vehicles}")
        print(f"Database before: {current_count}")
        print(f"Database after: {final_count}")
        print(f"New items added: {saved_ships + saved_vehicles}")
        
        if final_count >= 250:
            print("🚀 EXCELLENT! Reached target of 254+ ships and vehicles!")
        elif final_count >= 200:
            print("📈 GREAT PROGRESS! Getting close to target!")
        elif saved_ships + saved_vehicles > 0:
            print("✅ PROGRESS! Added new ships to database!")
        
        if failed:
            print(f"\n⚠️ Ships that could not be found ({len(failed)}):")
            for ship in failed[:10]:  # Show first 10
                print(f"  • {ship}")
            if len(failed) > 10:
                print(f"  ... and {len(failed) - 10} more")
    
    finally:
        await scraper.close()

if __name__ == "__main__":
    asyncio.run(main())