"""
Global Military Aircraft Database
Comprehensive database of known military aircraft worldwide with detailed metadata
"""

import json
from typing import Dict, List, Optional
from datetime import datetime

class GlobalMilitaryAircraftDatabase:
    def __init__(self):
        self.aircraft_database = self._initialize_database()
    
    def _initialize_database(self) -> Dict:
        """Initialize comprehensive military aircraft database"""
        return {
            # UNITED STATES MILITARY AIRCRAFT
            "US_MILITARY": {
                # US Air Force
                "C-17A_GLOBEMASTER": {
                    "type": "Strategic Transport",
                    "manufacturer": "Boeing",
                    "operator": "US Air Force",
                    "first_flight": "1991",
                    "status": "Operational",
                    "total_built": 279,
                    "unit_cost": "$218M",
                    "bases": ["Dover AFB", "McChord AFB", "Charleston AFB", "Travis AFB"],
                    "tail_numbers": ["07-7172", "08-8190", "09-9211", "10-0217"],
                    "icao_hex_ranges": ["AE0000-AEFFFF"],
                    "callsign_patterns": ["RCH", "REACH"]
                },
                "KC-135R_STRATOTANKER": {
                    "type": "Aerial Refueling",
                    "manufacturer": "Boeing",
                    "operator": "US Air Force",
                    "first_flight": "1956",
                    "status": "Operational",
                    "total_built": 803,
                    "unit_cost": "$53M",
                    "bases": ["MacDill AFB", "Offutt AFB", "Fairchild AFB"],
                    "tail_numbers": ["57-1418", "62-3529", "63-8877"],
                    "icao_hex_ranges": ["AE0000-AEFFFF"],
                    "callsign_patterns": ["SHELL", "COPPER"]
                },
                "F-22A_RAPTOR": {
                    "type": "Air Superiority Fighter",
                    "manufacturer": "Lockheed Martin",
                    "operator": "US Air Force",
                    "first_flight": "1997",
                    "status": "Operational",
                    "total_built": 195,
                    "unit_cost": "$150M",
                    "bases": ["Langley AFB", "Elmendorf AFB", "Tyndall AFB"],
                    "tail_numbers": ["04-4068", "05-4086", "06-4108"],
                    "icao_hex_ranges": ["AE0000-AEFFFF"],
                    "callsign_patterns": ["KNIFE", "RAPTOR"]
                },
                
                # US Navy
                "F/A-18F_SUPER_HORNET": {
                    "type": "Multirole Fighter",
                    "manufacturer": "Boeing",
                    "operator": "US Navy",
                    "first_flight": "1995",
                    "status": "Operational",
                    "total_built": 608,
                    "unit_cost": "$70M",
                    "bases": ["NAS Oceana", "NAS Lemoore", "NAS Whidbey Island"],
                    "tail_numbers": ["166620", "168493", "169143"],
                    "icao_hex_ranges": ["AE0000-AEFFFF"],
                    "callsign_patterns": ["RHINO", "BULLET"]
                },
                "C-40A_CLIPPER": {
                    "type": "VIP Transport",
                    "manufacturer": "Boeing",
                    "operator": "US Navy",
                    "first_flight": "2001",
                    "status": "Operational",
                    "total_built": 14,
                    "unit_cost": "$70M",
                    "bases": ["Andrews AFB", "NAS Norfolk"],
                    "tail_numbers": ["165829", "168981", "166693"],
                    "icao_hex_ranges": ["AE0000-AEFFFF"],
                    "callsign_patterns": ["CNV", "CONVOY"]
                },
                
                # US Coast Guard
                "MH-65D_DOLPHIN": {
                    "type": "Search & Rescue Helicopter",
                    "manufacturer": "Eurocopter",
                    "operator": "US Coast Guard",
                    "first_flight": "1984",
                    "status": "Operational",
                    "total_built": 102,
                    "unit_cost": "$15M",
                    "bases": ["Coast Guard Air Station", "Elizabeth City", "Cape Cod"],
                    "tail_numbers": ["6547", "6565", "6031"],
                    "icao_hex_ranges": ["AE0000-AEFFFF"],
                    "callsign_patterns": ["C6547", "C6565"]
                },
                
                # Presidential Aircraft
                "VC-25A_AIR_FORCE_ONE": {
                    "type": "Presidential Transport",
                    "manufacturer": "Boeing",
                    "operator": "US Air Force/Presidential Airlift Group",
                    "first_flight": "1987",
                    "status": "Operational",
                    "total_built": 2,
                    "unit_cost": "$325M",
                    "bases": ["Andrews AFB"],
                    "tail_numbers": ["28000", "29000"],
                    "icao_hex_ranges": ["AE0000-AEFFFF"],
                    "callsign_patterns": ["AF1", "AF2"],
                    "vip_status": "Presidential"
                }
            },
            
            # UNITED KINGDOM MILITARY AIRCRAFT
            "UK_MILITARY": {
                "TYPHOON_FGR4": {
                    "type": "Multirole Fighter",
                    "manufacturer": "BAE Systems",
                    "operator": "Royal Air Force",
                    "first_flight": "1994",
                    "status": "Operational",
                    "total_built": 160,
                    "unit_cost": "$125M",
                    "bases": ["RAF Coningsby", "RAF Lossiemouth"],
                    "tail_numbers": ["ZK354", "ZK318", "ZK349"],
                    "icao_hex_ranges": ["400000-43FFFF"],
                    "callsign_patterns": ["TYPHOON", "EUROFIGHTER"]
                },
                "A400M_ATLAS": {
                    "type": "Military Transport",
                    "manufacturer": "Airbus",
                    "operator": "Royal Air Force",
                    "first_flight": "2009",
                    "status": "Operational",
                    "total_built": 22,
                    "unit_cost": "$170M",
                    "bases": ["RAF Brize Norton"],
                    "tail_numbers": ["ZM400", "ZM401", "ZM402"],
                    "icao_hex_ranges": ["400000-43FFFF"],
                    "callsign_patterns": ["ASCOT"]
                },
                "VOYAGER_KC3": {
                    "type": "Aerial Refueling/Transport",
                    "manufacturer": "Airbus",
                    "operator": "Royal Air Force",
                    "first_flight": "2011",
                    "status": "Operational",
                    "total_built": 14,
                    "unit_cost": "$200M",
                    "bases": ["RAF Brize Norton"],
                    "tail_numbers": ["ZZ330", "ZZ331", "ZZ332"],
                    "icao_hex_ranges": ["400000-43FFFF"],
                    "callsign_patterns": ["TARTAN"]
                }
            },
            
            # GERMAN MILITARY AIRCRAFT
            "GERMAN_MILITARY": {
                "EUROFIGHTER_TYPHOON": {
                    "type": "Air Superiority Fighter",
                    "manufacturer": "Airbus Defence",
                    "operator": "German Air Force (Luftwaffe)",
                    "first_flight": "1994",
                    "status": "Operational",
                    "total_built": 143,
                    "unit_cost": "$125M",
                    "bases": ["Laage Air Base", "Neuburg Air Base"],
                    "tail_numbers": ["30+26", "31+00", "30+90"],
                    "icao_hex_ranges": ["3C0000-3DFFFF"],
                    "callsign_patterns": ["GAF", "GAFTT"]
                },
                "A400M_GRIZZLY": {
                    "type": "Military Transport",
                    "manufacturer": "Airbus",
                    "operator": "German Air Force",
                    "first_flight": "2013",
                    "status": "Operational",
                    "total_built": 53,
                    "unit_cost": "$170M",
                    "bases": ["Wunstorf Air Base"],
                    "tail_numbers": ["54+01", "54+02", "54+03"],
                    "icao_hex_ranges": ["3C0000-3DFFFF"],
                    "callsign_patterns": ["GAF", "GERMAN"]
                }
            },
            
            # FRENCH MILITARY AIRCRAFT
            "FRENCH_MILITARY": {
                "RAFALE_C": {
                    "type": "Multirole Fighter",
                    "manufacturer": "Dassault Aviation",
                    "operator": "French Air Force",
                    "first_flight": "1986",
                    "status": "Operational",
                    "total_built": 234,
                    "unit_cost": "$85M",
                    "bases": ["BA 113 Saint-Dizier", "BA 118 Mont-de-Marsan"],
                    "tail_numbers": ["113-GX", "4-GL", "30-GU"],
                    "icao_hex_ranges": ["380000-3BFFFF"],
                    "callsign_patterns": ["COTAM", "RAMEX"]
                },
                "A400M": {
                    "type": "Military Transport",
                    "manufacturer": "Airbus",
                    "operator": "French Air Force",
                    "first_flight": "2013",
                    "status": "Operational",
                    "total_built": 50,
                    "unit_cost": "$170M",
                    "bases": ["BA 123 Orléans"],
                    "tail_numbers": ["F-RBAA", "F-RBAB", "F-RBAC"],
                    "icao_hex_ranges": ["380000-3BFFFF"],
                    "callsign_patterns": ["COTAM"]
                }
            },
            
            # JAPANESE MILITARY AIRCRAFT
            "JAPANESE_MILITARY": {
                "F-15J_EAGLE": {
                    "type": "Air Superiority Fighter",
                    "manufacturer": "Mitsubishi",
                    "operator": "Japan Air Self-Defense Force",
                    "first_flight": "1980",
                    "status": "Operational",
                    "total_built": 213,
                    "unit_cost": "$55M",
                    "bases": ["Chitose Air Base", "Nyutabaru Air Base"],
                    "tail_numbers": ["02-8801", "12-8803", "22-8805"],
                    "icao_hex_ranges": ["840000-87FFFF"],
                    "callsign_patterns": ["JAF", "JASDF"]
                },
                "KC-767J": {
                    "type": "Aerial Refueling",
                    "manufacturer": "Boeing",
                    "operator": "Japan Air Self-Defense Force",
                    "first_flight": "2006",
                    "status": "Operational",
                    "total_built": 4,
                    "unit_cost": "$190M",
                    "bases": ["Komaki Air Base"],
                    "tail_numbers": ["07-3604", "97-3602"],
                    "icao_hex_ranges": ["840000-87FFFF"],
                    "callsign_patterns": ["JAF"]
                }
            },
            
            # CANADIAN MILITARY AIRCRAFT
            "CANADIAN_MILITARY": {
                "CF-188_HORNET": {
                    "type": "Multirole Fighter",
                    "manufacturer": "McDonnell Douglas",
                    "operator": "Royal Canadian Air Force",
                    "first_flight": "1982",
                    "status": "Operational",
                    "total_built": 138,
                    "unit_cost": "$55M",
                    "bases": ["CFB Cold Lake", "CFB Bagotville"],
                    "tail_numbers": ["188701", "188702", "188703"],
                    "icao_hex_ranges": ["C00000-C7FFFF"],
                    "callsign_patterns": ["CANFORCE", "RCAF"]
                },
                "CC-177_GLOBEMASTER": {
                    "type": "Strategic Transport",
                    "manufacturer": "Boeing",
                    "operator": "Royal Canadian Air Force",
                    "first_flight": "2007",
                    "status": "Operational",
                    "total_built": 5,
                    "unit_cost": "$230M",
                    "bases": ["CFB Trenton"],
                    "tail_numbers": ["177701", "177702", "177703"],
                    "icao_hex_ranges": ["C00000-C7FFFF"],
                    "callsign_patterns": ["CANFORCE"]
                }
            },
            
            # ISRAELI MILITARY AIRCRAFT
            "ISRAELI_MILITARY": {
                "F-35I_ADIR": {
                    "type": "Stealth Fighter",
                    "manufacturer": "Lockheed Martin",
                    "operator": "Israeli Air Force",
                    "first_flight": "2016",
                    "status": "Operational",
                    "total_built": 50,
                    "unit_cost": "$110M",
                    "bases": ["Nevatim Airbase"],
                    "tail_numbers": ["901", "902", "903"],
                    "icao_hex_ranges": ["738000-73BFFF"],
                    "callsign_patterns": ["IAF"]
                },
                "F-16I_SUFA": {
                    "type": "Multirole Fighter",
                    "manufacturer": "Lockheed Martin",
                    "operator": "Israeli Air Force",
                    "first_flight": "2003",
                    "status": "Operational",
                    "total_built": 102,
                    "unit_cost": "$45M",
                    "bases": ["Ramon Airbase", "Ramat David Airbase"],
                    "tail_numbers": ["459", "460", "461"],
                    "icao_hex_ranges": ["738000-73BFFF"],
                    "callsign_patterns": ["IAF"]
                }
            },
            
            # AUSTRALIAN MILITARY AIRCRAFT
            "AUSTRALIAN_MILITARY": {
                "F/A-18F_SUPER_HORNET": {
                    "type": "Multirole Fighter",
                    "manufacturer": "Boeing",
                    "operator": "Royal Australian Air Force",
                    "first_flight": "2009",
                    "status": "Operational",
                    "total_built": 24,
                    "unit_cost": "$70M",
                    "bases": ["RAAF Base Amberley"],
                    "tail_numbers": ["A44-201", "A44-202", "A44-203"],
                    "icao_hex_ranges": ["7C0000-7FFFFF"],
                    "callsign_patterns": ["AUSSIE", "RAAF"]
                }
            },
            
            # BRAZILIAN MILITARY AIRCRAFT (AUTHENTIC ONLY)
            "BRAZILIAN_MILITARY": {
                "A-29_SUPER_TUCANO": {
                    "type": "Light Attack Aircraft",
                    "manufacturer": "Embraer",
                    "operator": "Brazilian Air Force",
                    "first_flight": "1999",
                    "status": "Operational",
                    "total_built": 170,
                    "unit_cost": "$9M",
                    "bases": ["Campo Grande Air Base"],
                    "tail_numbers": ["FAB5917", "FAB5918", "FAB5919"],
                    "icao_hex_ranges": ["E40000-E7FFFF"],
                    "callsign_patterns": ["FAB"],
                    "note": "Only authentic FAB callsigns, not civilian PS*/PT*/PP*"
                }
            },
            
            # RUSSIAN MILITARY AIRCRAFT
            "RUSSIAN_MILITARY": {
                "SU-35S_FLANKER": {
                    "type": "Air Superiority Fighter",
                    "manufacturer": "Sukhoi",
                    "operator": "Russian Air Force",
                    "first_flight": "2008",
                    "status": "Operational",
                    "total_built": 132,
                    "unit_cost": "$85M",
                    "bases": ["Akhtubinsk Air Base", "Dzemgi Air Base"],
                    "tail_numbers": ["RF-81719", "RF-81720", "RF-81721"],
                    "icao_hex_ranges": ["150000-18FFFF"],
                    "callsign_patterns": ["RFF", "ROSSIYA"]
                },
                "TU-95MS_BEAR": {
                    "type": "Strategic Bomber",
                    "manufacturer": "Tupolev",
                    "operator": "Russian Air Force",
                    "first_flight": "1952",
                    "status": "Operational",
                    "total_built": 500,
                    "unit_cost": "$284M",
                    "bases": ["Engels Air Base"],
                    "tail_numbers": ["RF-94124", "RF-94125", "RF-94126"],
                    "icao_hex_ranges": ["150000-18FFFF"],
                    "callsign_patterns": ["BEAR"]
                }
            },
            
            # CHINESE MILITARY AIRCRAFT
            "CHINESE_MILITARY": {
                "J-20_MIGHTY_DRAGON": {
                    "type": "Stealth Fighter",
                    "manufacturer": "Chengdu",
                    "operator": "People's Liberation Army Air Force",
                    "first_flight": "2011",
                    "status": "Operational",
                    "total_built": 200,
                    "unit_cost": "$110M",
                    "bases": ["Dingxin Air Base"],
                    "tail_numbers": ["78271", "78272", "78273"],
                    "icao_hex_ranges": ["780000-7BFFFF"],
                    "callsign_patterns": ["PLAAF", "DRAGON"]
                }
            },
            
            # INDIAN MILITARY AIRCRAFT
            "INDIAN_MILITARY": {
                "SU-30MKI": {
                    "type": "Multirole Fighter",
                    "manufacturer": "Hindustan Aeronautics",
                    "operator": "Indian Air Force",
                    "first_flight": "2002",
                    "status": "Operational",
                    "total_built": 272,
                    "unit_cost": "$75M",
                    "bases": ["Pune Air Force Station"],
                    "tail_numbers": ["SB001", "SB002", "SB003"],
                    "icao_hex_ranges": ["800000-83FFFF"],
                    "callsign_patterns": ["INDIA"]
                }
            },
            
            # ELITE PRIVATE AIRCRAFT - BILLIONAIRES & CEOS
            "ELITE_PRIVATE": {
                # Elon Musk Fleet
                "ELON_MUSK_G650ER": {
                    "type": "Ultra Long Range Business Jet",
                    "manufacturer": "Gulfstream",
                    "model": "G650ER",
                    "owner": "Elon Musk",
                    "owner_type": "Tech Billionaire",
                    "company": "Tesla/SpaceX/X",
                    "net_worth": "$219B",
                    "first_flight": "2019",
                    "status": "Operational",
                    "unit_cost": "$70M",
                    "range": "7,500 nm",
                    "base_airports": ["Austin-Bergstrom (KAUS)", "Hawthorne (KHHR)", "Brownsville (KBRO)"],
                    "tail_numbers": ["N628TS"],
                    "icao_hex_ranges": ["A00000-AFFFFF"],
                    "callsign_patterns": ["N628TS"],
                    "tracking_priority": "Maximum"
                },
                
                # Jeff Bezos Fleet
                "BEZOS_G650ER": {
                    "type": "Ultra Long Range Business Jet", 
                    "manufacturer": "Gulfstream",
                    "model": "G650ER",
                    "owner": "Jeff Bezos",
                    "owner_type": "Tech Billionaire",
                    "company": "Amazon/Blue Origin",
                    "net_worth": "$171B",
                    "first_flight": "2015",
                    "status": "Operational",
                    "unit_cost": "$70M",
                    "range": "7,500 nm",
                    "base_airports": ["Seattle-Boeing Field (KBFI)", "Van Horn (E38)"],
                    "tail_numbers": ["N271DV"],
                    "icao_hex_ranges": ["A00000-AFFFFF"],
                    "callsign_patterns": ["N271DV"],
                    "tracking_priority": "Maximum"
                },
                
                # Bill Gates Fleet
                "GATES_BD700": {
                    "type": "Ultra Long Range Business Jet",
                    "manufacturer": "Bombardier",
                    "model": "Global Express BD-700",
                    "owner": "Bill Gates",
                    "owner_type": "Tech Billionaire",
                    "company": "Microsoft/Gates Foundation",
                    "net_worth": "$128B",
                    "first_flight": "1996",
                    "status": "Operational",
                    "unit_cost": "$40M",
                    "range": "6,700 nm",
                    "base_airports": ["Seattle-Boeing Field (KBFI)"],
                    "tail_numbers": ["N887WM"],
                    "icao_hex_ranges": ["A00000-AFFFFF"],
                    "callsign_patterns": ["N887WM"],
                    "tracking_priority": "Maximum"
                },
                
                # Warren Buffett Fleet
                "BUFFETT_NETJETS": {
                    "type": "Business Jet",
                    "manufacturer": "Various",
                    "model": "NetJets Fleet",
                    "owner": "Warren Buffett",
                    "owner_type": "Investment Billionaire",
                    "company": "Berkshire Hathaway",
                    "net_worth": "$118B",
                    "first_flight": "Various",
                    "status": "Operational",
                    "unit_cost": "Various",
                    "range": "Various",
                    "base_airports": ["Omaha (KOMA)"],
                    "tail_numbers": ["Various NetJets"],
                    "icao_hex_ranges": ["A00000-AFFFFF"],
                    "callsign_patterns": ["EJA", "NETJETS"],
                    "tracking_priority": "High"
                },
                
                # Mark Zuckerberg Fleet
                "ZUCKERBERG_G650": {
                    "type": "Ultra Long Range Business Jet",
                    "manufacturer": "Gulfstream",
                    "model": "G650",
                    "owner": "Mark Zuckerberg",
                    "owner_type": "Tech Billionaire",
                    "company": "Meta (Facebook)",
                    "net_worth": "$106B",
                    "first_flight": "2014",
                    "status": "Operational",
                    "unit_cost": "$65M",
                    "range": "7,000 nm",
                    "base_airports": ["San Jose (KSJC)", "Palo Alto (KPAO)"],
                    "tail_numbers": ["N68885"],
                    "icao_hex_ranges": ["A00000-AFFFFF"],
                    "callsign_patterns": ["N68885"],
                    "tracking_priority": "Maximum"
                },
                
                # Larry Ellison Fleet
                "ELLISON_G650": {
                    "type": "Ultra Long Range Business Jet",
                    "manufacturer": "Gulfstream", 
                    "model": "G650",
                    "owner": "Larry Ellison",
                    "owner_type": "Tech Billionaire",
                    "company": "Oracle",
                    "net_worth": "$102B",
                    "first_flight": "2013",
                    "status": "Operational",
                    "unit_cost": "$65M",
                    "range": "7,000 nm",
                    "base_airports": ["San Jose (KSJC)", "Lanai (PHNY)"],
                    "tail_numbers": ["N2ORCL"],
                    "icao_hex_ranges": ["A00000-AFFFFF"],
                    "callsign_patterns": ["N2ORCL"],
                    "tracking_priority": "Maximum"
                },
                
                # Sergey Brin Fleet
                "BRIN_767": {
                    "type": "VIP Airliner",
                    "manufacturer": "Boeing",
                    "model": "767-200",
                    "owner": "Sergey Brin",
                    "owner_type": "Tech Billionaire",
                    "company": "Google/Alphabet",
                    "net_worth": "$95B",
                    "first_flight": "2007",
                    "status": "Operational",
                    "unit_cost": "$100M",
                    "range": "6,600 nm",
                    "base_airports": ["San Jose (KSJC)"],
                    "tail_numbers": ["N767BA"],
                    "icao_hex_ranges": ["A00000-AFFFFF"],
                    "callsign_patterns": ["N767BA"],
                    "tracking_priority": "Maximum"
                },
                
                # Larry Page Fleet
                "PAGE_767": {
                    "type": "VIP Airliner",
                    "manufacturer": "Boeing",
                    "model": "767-200",
                    "owner": "Larry Page",
                    "owner_type": "Tech Billionaire",
                    "company": "Google/Alphabet",
                    "net_worth": "$93B",
                    "first_flight": "2005",
                    "status": "Operational",
                    "unit_cost": "$100M",
                    "range": "6,600 nm",
                    "base_airports": ["San Jose (KSJC)", "Palo Alto (KPAO)"],
                    "tail_numbers": ["N88PH"],
                    "icao_hex_ranges": ["A00000-AFFFFF"],
                    "callsign_patterns": ["N88PH"],
                    "tracking_priority": "Maximum"
                },
                
                # Steve Ballmer Fleet
                "BALLMER_G650": {
                    "type": "Ultra Long Range Business Jet",
                    "manufacturer": "Gulfstream",
                    "model": "G650",
                    "owner": "Steve Ballmer",
                    "owner_type": "Tech Billionaire",
                    "company": "Microsoft/LA Clippers",
                    "net_worth": "$80B",
                    "first_flight": "2014",
                    "status": "Operational",
                    "unit_cost": "$65M",
                    "range": "7,000 nm",
                    "base_airports": ["Seattle-Boeing Field (KBFI)", "Los Angeles (KLAX)"],
                    "tail_numbers": ["N650SB"],
                    "icao_hex_ranges": ["A00000-AFFFFF"],
                    "callsign_patterns": ["N650SB"],
                    "tracking_priority": "High"
                },
                
                # Michael Dell Fleet
                "DELL_G650": {
                    "type": "Ultra Long Range Business Jet",
                    "manufacturer": "Gulfstream",
                    "model": "G650",
                    "owner": "Michael Dell",
                    "owner_type": "Tech Billionaire",
                    "company": "Dell Technologies",
                    "net_worth": "$70B",
                    "first_flight": "2015",
                    "status": "Operational",
                    "unit_cost": "$65M",
                    "range": "7,000 nm",
                    "base_airports": ["Austin-Bergstrom (KAUS)"],
                    "tail_numbers": ["N650MD"],
                    "icao_hex_ranges": ["A00000-AFFFFF"],
                    "callsign_patterns": ["N650MD"],
                    "tracking_priority": "High"
                },
                
                # ROYAL AIRCRAFT
                "UK_ROYAL_BAE146": {
                    "type": "Royal Transport",
                    "manufacturer": "BAE Systems",
                    "model": "BAe 146-100",
                    "owner": "British Royal Family",
                    "owner_type": "Royalty",
                    "company": "Crown Estate",
                    "net_worth": "Priceless",
                    "first_flight": "1986",
                    "status": "Operational",
                    "unit_cost": "$50M",
                    "range": "1,700 nm",
                    "base_airports": ["RAF Northolt"],
                    "tail_numbers": ["ZE700", "ZE701"],
                    "icao_hex_ranges": ["400000-43FFFF"],
                    "callsign_patterns": ["KITTYHAWK"],
                    "tracking_priority": "Maximum",
                    "vip_status": "Royal"
                },
                
                # GOVERNMENT VIP AIRCRAFT
                "GERMAN_CHANCELLOR_A340": {
                    "type": "Government VIP Transport",
                    "manufacturer": "Airbus",
                    "model": "A340-300",
                    "owner": "German Government",
                    "owner_type": "Government",
                    "company": "German Air Force",
                    "net_worth": "Government Asset",
                    "first_flight": "2010",
                    "status": "Operational",
                    "unit_cost": "$200M",
                    "range": "8,000 nm",
                    "base_airports": ["Berlin Brandenburg (EDDB)"],
                    "tail_numbers": ["16+01"],
                    "icao_hex_ranges": ["3C0000-3DFFFF"],
                    "callsign_patterns": ["GAF", "GERMAN"],
                    "tracking_priority": "Maximum",
                    "vip_status": "Government VIP"
                },
                
                # MEGA YACHT OWNER AIRCRAFT
                "ABRAMOVICH_767": {
                    "type": "VIP Airliner",
                    "manufacturer": "Boeing",
                    "model": "767-33A/ER",
                    "owner": "Roman Abramovich",
                    "owner_type": "Oligarch/Business Magnate",
                    "company": "Various Holdings",
                    "net_worth": "$13B",
                    "first_flight": "2004",
                    "status": "Operational",
                    "unit_cost": "$170M",
                    "range": "6,600 nm",
                    "base_airports": ["Various International"],
                    "tail_numbers": ["P4-MES"],
                    "icao_hex_ranges": ["068000-068FFF"],
                    "callsign_patterns": ["P4-MES"],
                    "tracking_priority": "High"
                },
                
                # MEDIA MOGULS
                "MURDOCH_G650": {
                    "type": "Ultra Long Range Business Jet",
                    "manufacturer": "Gulfstream",
                    "model": "G650",
                    "owner": "Rupert Murdoch",
                    "owner_type": "Media Mogul",
                    "company": "News Corp/Fox",
                    "net_worth": "$18B",
                    "first_flight": "2014",
                    "status": "Operational",
                    "unit_cost": "$65M",
                    "range": "7,000 nm",
                    "base_airports": ["Los Angeles (KLAX)", "New York (KJFK)"],
                    "tail_numbers": ["N2RM"],
                    "icao_hex_ranges": ["A00000-AFFFFF"],
                    "callsign_patterns": ["N2RM"],
                    "tracking_priority": "High"
                }
            }
        }
    
    def get_aircraft_by_callsign(self, callsign: str) -> Optional[Dict]:
        """Get aircraft information by callsign pattern"""
        callsign = callsign.upper().strip()
        
        for category, aircraft_list in self.aircraft_database.items():
            for aircraft_type, data in aircraft_list.items():
                patterns = data.get('callsign_patterns', [])
                for pattern in patterns:
                    if pattern in callsign:
                        return {
                            'category': category.replace('_MILITARY', '').replace('_PRIVATE', ''),
                            'aircraft_type': aircraft_type,
                            'is_elite': 'ELITE_PRIVATE' in category,
                            'is_military': 'MILITARY' in category,
                            **data
                        }
        return None
    
    def get_aircraft_by_icao(self, icao24: str) -> Optional[Dict]:
        """Get aircraft information by ICAO 24-bit hex code"""
        icao24 = icao24.upper().strip()
        
        for category, aircraft_list in self.aircraft_database.items():
            for aircraft_type, data in aircraft_list.items():
                hex_ranges = data.get('icao_hex_ranges', [])
                for hex_range in hex_ranges:
                    if '-' in hex_range:
                        start, end = hex_range.split('-')
                        if start <= icao24 <= end:
                            return {
                                'category': category.replace('_MILITARY', '').replace('_PRIVATE', ''),
                                'aircraft_type': aircraft_type,
                                'is_elite': 'ELITE_PRIVATE' in category,
                                'is_military': 'MILITARY' in category,
                                **data
                            }
                    else:
                        if icao24.startswith(hex_range):
                            return {
                                'category': category.replace('_MILITARY', '').replace('_PRIVATE', ''),
                                'aircraft_type': aircraft_type,
                                'is_elite': 'ELITE_PRIVATE' in category,
                                'is_military': 'MILITARY' in category,
                                **data
                            }
        return None
    
    def get_aircraft_by_tail_number(self, tail_number: str) -> Optional[Dict]:
        """Get aircraft information by tail number/registration"""
        tail_number = tail_number.upper().strip()
        
        for category, aircraft_list in self.aircraft_database.items():
            for aircraft_type, data in aircraft_list.items():
                tail_numbers = data.get('tail_numbers', [])
                if tail_number in tail_numbers:
                    return {
                        'category': category.replace('_MILITARY', '').replace('_PRIVATE', ''),
                        'aircraft_type': aircraft_type,
                        'is_elite': 'ELITE_PRIVATE' in category,
                        'is_military': 'MILITARY' in category,
                        **data
                    }
        return None
    
    def search_aircraft(self, query: str) -> List[Dict]:
        """Search aircraft database by any field"""
        query = query.upper().strip()
        results = []
        
        for category, aircraft_list in self.aircraft_database.items():
            for aircraft_type, data in aircraft_list.items():
                # Search in all text fields including elite private data
                searchable_text = f"{aircraft_type} {data.get('manufacturer', '')} {data.get('operator', '')} {data.get('owner', '')} {data.get('company', '')} {' '.join(data.get('callsign_patterns', []))} {' '.join(data.get('tail_numbers', []))} {' '.join(data.get('bases', []))} {' '.join(data.get('base_airports', []))}"
                
                if query in searchable_text.upper():
                    results.append({
                        'category': category.replace('_MILITARY', '').replace('_PRIVATE', ''),
                        'aircraft_type': aircraft_type,
                        'is_elite': 'ELITE_PRIVATE' in category,
                        'is_military': 'MILITARY' in category,
                        **data
                    })
        
        return results
    
    def get_all_callsign_patterns(self) -> List[str]:
        """Get all known military and elite callsign patterns"""
        patterns = []
        for category, aircraft_list in self.aircraft_database.items():
            for aircraft_type, data in aircraft_list.items():
                patterns.extend(data.get('callsign_patterns', []))
        return list(set(patterns))
    
    def get_elite_tail_numbers(self) -> List[str]:
        """Get all known elite private aircraft tail numbers"""
        elite_tails = []
        for category, aircraft_list in self.aircraft_database.items():
            if 'ELITE_PRIVATE' in category:
                for aircraft_type, data in aircraft_list.items():
                    elite_tails.extend(data.get('tail_numbers', []))
        return list(set(elite_tails))
    
    def get_all_icao_ranges(self) -> List[str]:
        """Get all known military and elite ICAO hex ranges"""
        ranges = []
        for category, aircraft_list in self.aircraft_database.items():
            for aircraft_type, data in aircraft_list.items():
                ranges.extend(data.get('icao_hex_ranges', []))
        return list(set(ranges))
    
    def validate_military_aircraft(self, callsign: str, icao24: str, tail_number: str = None) -> Dict:
        """Comprehensive validation of military aircraft"""
        validation_result = {
            'is_military': False,
            'confidence': 0.0,
            'aircraft_data': None,
            'validation_method': None
        }
        
        # Try callsign validation first (highest confidence)
        aircraft_data = self.get_aircraft_by_callsign(callsign)
        if aircraft_data:
            validation_result.update({
                'is_military': True,
                'confidence': 0.95,
                'aircraft_data': aircraft_data,
                'validation_method': 'callsign_pattern'
            })
            return validation_result
        
        # Try ICAO validation (medium confidence)
        aircraft_data = self.get_aircraft_by_icao(icao24)
        if aircraft_data:
            validation_result.update({
                'is_military': True,
                'confidence': 0.75,
                'aircraft_data': aircraft_data,
                'validation_method': 'icao_hex_range'
            })
            return validation_result
        
        # Try tail number validation (high confidence if match)
        if tail_number:
            aircraft_data = self.get_aircraft_by_tail_number(tail_number)
            if aircraft_data:
                validation_result.update({
                    'is_military': True,
                    'confidence': 0.90,
                    'aircraft_data': aircraft_data,
                    'validation_method': 'tail_number'
                })
                return validation_result
        
        return validation_result

# Global instance
military_aircraft_db = GlobalMilitaryAircraftDatabase()

# Export functions for easy integration
def get_military_aircraft_info(callsign: str, icao24: str, tail_number: str = None) -> Optional[Dict]:
    """Main function to get military aircraft information"""
    validation = military_aircraft_db.validate_military_aircraft(callsign, icao24, tail_number)
    return validation.get('aircraft_data') if validation['is_military'] else None

def is_known_military_aircraft(callsign: str, icao24: str) -> bool:
    """Check if aircraft is in known military database"""
    validation = military_aircraft_db.validate_military_aircraft(callsign, icao24)
    return validation['is_military']

def get_aircraft_owner_info(callsign: str, icao24: str, tail_number: str = "") -> Dict:
    """Get detailed ownership and operational information"""
    aircraft_data = get_military_aircraft_info(callsign, icao24, tail_number)
    if aircraft_data:
        return {
            'owner': aircraft_data.get('operator') or aircraft_data.get('owner', 'Unknown'),
            'owner_type': aircraft_data.get('owner_type', 'Unknown'),
            'company': aircraft_data.get('company', 'Unknown'),
            'net_worth': aircraft_data.get('net_worth', 'Unknown'),
            'category': aircraft_data.get('category', 'Unknown'),
            'manufacturer': aircraft_data.get('manufacturer', 'Unknown'),
            'model': aircraft_data.get('model', 'Unknown'),
            'type': aircraft_data.get('type', 'Unknown'),
            'first_flight': aircraft_data.get('first_flight', 'Unknown'),
            'status': aircraft_data.get('status', 'Unknown'),
            'bases': aircraft_data.get('bases') or aircraft_data.get('base_airports', []),
            'unit_cost': aircraft_data.get('unit_cost', 'Unknown'),
            'total_built': aircraft_data.get('total_built', 'Unknown'),
            'range': aircraft_data.get('range', 'Unknown'),
            'vip_status': aircraft_data.get('vip_status', 'Standard'),
            'tracking_priority': aircraft_data.get('tracking_priority', 'Standard'),
            'is_elite': aircraft_data.get('is_elite', False),
            'is_military': aircraft_data.get('is_military', False)
        }
    return {}

def get_elite_aircraft_info(callsign: str, icao24: str, tail_number: str = "") -> Optional[Dict]:
    """Get elite private aircraft information specifically"""
    validation = military_aircraft_db.validate_military_aircraft(callsign, icao24, tail_number)
    aircraft_data = validation.get('aircraft_data')
    if aircraft_data and aircraft_data.get('is_elite', False):
        return aircraft_data
    return None

def is_known_elite_aircraft(callsign: str, icao24: str, tail_number: str = "") -> bool:
    """Check if aircraft is in known elite private database"""
    elite_data = get_elite_aircraft_info(callsign, icao24, tail_number)
    return elite_data is not None

def is_defense_contractor_aircraft(callsign: str, tail_number: str = "", operator: str = "") -> Dict:
    """Check if aircraft belongs to defense contractors"""
    defense_contractors = {
        'lockheed_martin': {
            'name': 'Lockheed Martin',
            'callsigns': ['LMT', 'LOCKHEED', 'SKUNK', 'STAR'],
            'tail_patterns': [r'N\d{3}LM', r'N\d{2}LM'],
            'operators': ['lockheed martin', 'skunk works'],
            'aircraft_types': ['F-35', 'F-22', 'C-130', 'P-3', 'C-5', 'U-2'],
            'category': 'Aerospace & Defense'
        },
        'boeing_defense': {
            'name': 'Boeing Defense',
            'callsigns': ['BOE', 'BOEING', 'PHANTOM', 'GREY'],
            'tail_patterns': [r'N\d{3}BA', r'N\d{2}BA'],
            'operators': ['boeing', 'boeing defense'],
            'aircraft_types': ['F/A-18', 'KC-46', 'P-8', 'C-17', 'AH-64', 'CH-47'],
            'category': 'Aerospace & Defense'
        },
        'northrop_grumman': {
            'name': 'Northrop Grumman',
            'callsigns': ['NGC', 'NORTHROP', 'SPIRIT', 'HAWK'],
            'tail_patterns': [r'N\d{3}NG', r'N\d{2}NG'],
            'operators': ['northrop grumman', 'northrop'],
            'aircraft_types': ['B-2', 'B-21', 'E-2', 'MQ-4', 'X-47'],
            'category': 'Aerospace & Defense'
        },
        'general_dynamics': {
            'name': 'General Dynamics',
            'callsigns': ['GD', 'DYNAMICS', 'ATLAS'],
            'tail_patterns': [r'N\d{3}GD', r'N\d{2}GD'],
            'operators': ['general dynamics'],
            'aircraft_types': ['F-16', 'F-111'],
            'category': 'Aerospace & Defense'
        },
        'raytheon': {
            'name': 'Raytheon Technologies',
            'callsigns': ['RTN', 'RAYTHEON', 'PATRIOT'],
            'tail_patterns': [r'N\d{3}RT', r'N\d{2}RT'],
            'operators': ['raytheon', 'raytheon technologies'],
            'aircraft_types': ['Beechcraft', 'Hawker', 'Premier'],
            'category': 'Aerospace & Defense'
        },
        'bae_systems': {
            'name': 'BAE Systems',
            'callsigns': ['BAE', 'SYSTEMS', 'HAWK'],
            'tail_patterns': [r'G-[A-Z]{4}', r'ZZ\d{3}'],
            'operators': ['bae systems', 'bae'],
            'aircraft_types': ['Hawk', 'Harrier', 'Tornado'],
            'category': 'Aerospace & Defense'
        }
    }
    
    import re
    
    for contractor_id, data in defense_contractors.items():
        # Check callsign patterns
        for pattern in data['callsigns']:
            if pattern.upper() in callsign.upper():
                return {
                    'is_defense_contractor': True,
                    'contractor': data['name'],
                    'contractor_id': contractor_id,
                    'category': data['category'],
                    'match_type': 'callsign',
                    'confidence': 0.9,
                    'aircraft_types': data['aircraft_types']
                }
        
        # Check tail number patterns
        if tail_number:
            for pattern in data['tail_patterns']:
                if re.match(pattern, tail_number.upper()):
                    return {
                        'is_defense_contractor': True,
                        'contractor': data['name'],
                        'contractor_id': contractor_id,
                        'category': data['category'],
                        'match_type': 'tail_number',
                        'confidence': 0.8,
                        'aircraft_types': data['aircraft_types']
                    }
        
        # Check operator patterns
        if operator:
            for op_pattern in data['operators']:
                if op_pattern.lower() in operator.lower():
                    return {
                        'is_defense_contractor': True,
                        'contractor': data['name'],
                        'contractor_id': contractor_id,
                        'category': data['category'],
                        'match_type': 'operator',
                        'confidence': 0.7,
                        'aircraft_types': data['aircraft_types']
                    }
    
    return {'is_defense_contractor': False}

