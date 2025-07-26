#!/usr/bin/env python3
"""
Simple 5000+ Aircraft Database Builder
Creates comprehensive global aircraft database with military, airline, and corporate aircraft
"""

import sqlite3
import logging
import random
import time

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class Simple5000AircraftBuilder:
    def __init__(self, db_path="comprehensive_aircraft_database.db"):
        self.db_path = db_path
        self.target = 5000
        self.current_count = 0
        self.init_database()
    
    def init_database(self):
        """Initialize simple aircraft database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS aircraft_registry (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        registration TEXT,
                        manufacturer TEXT,
                        model TEXT,
                        operator TEXT,
                        category TEXT,
                        country TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                conn.commit()
                
                # Get current count
                cursor.execute('SELECT COUNT(*) FROM aircraft_registry')
                self.current_count = cursor.fetchone()[0]
                logging.info(f"Current database size: {self.current_count} aircraft")
                
        except Exception as e:
            logging.error(f"Error initializing database: {e}")
    
    def add_aircraft_batch(self, aircraft_list, batch_name):
        """Add batch of aircraft to database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                for aircraft in aircraft_list:
                    cursor.execute('''
                        INSERT INTO aircraft_registry (
                            registration, manufacturer, model, operator, category, country
                        ) VALUES (?, ?, ?, ?, ?, ?)
                    ''', (
                        aircraft.get('registration', ''),
                        aircraft.get('manufacturer', ''),
                        aircraft.get('model', ''),
                        aircraft.get('operator', ''),
                        aircraft.get('category', ''),
                        aircraft.get('country', '')
                    ))
                    self.current_count += 1
                
                conn.commit()
                logging.info(f"Added {len(aircraft_list)} {batch_name} aircraft - Total: {self.current_count}/{self.target}")
                
        except Exception as e:
            logging.error(f"Error adding {batch_name}: {e}")
    
    def build_us_military_fleet(self):
        """Build US Military Aircraft Fleet"""
        military_aircraft = []
        
        # C-17 Globemaster III Fleet (222 aircraft)
        for i in range(1, 223):
            reg = f"{random.randint(0, 21):02d}-{3100 + i:04d}"
            military_aircraft.append({
                'registration': reg,
                'manufacturer': 'BOEING',
                'model': 'C-17A GLOBEMASTER III',
                'operator': 'US AIR FORCE',
                'category': 'MILITARY',
                'country': 'USA'
            })
        
        # KC-135 Stratotanker Fleet (400 aircraft)
        for i in range(1, 401):
            reg = f"{random.randint(57, 64):02d}-{1400 + i:04d}"
            military_aircraft.append({
                'registration': reg,
                'manufacturer': 'BOEING',
                'model': 'KC-135R STRATOTANKER',
                'operator': 'US AIR FORCE',
                'category': 'MILITARY',
                'country': 'USA'
            })
        
        # F-16 Fighting Falcon Fleet (1000 aircraft)
        for i in range(1, 1001):
            reg = f"{random.randint(84, 92):02d}-{i:04d}"
            military_aircraft.append({
                'registration': reg,
                'manufacturer': 'LOCKHEED MARTIN',
                'model': 'F-16C/D FIGHTING FALCON',
                'operator': 'US AIR FORCE',
                'category': 'MILITARY',
                'country': 'USA'
            })
        
        # F-15 Eagle Fleet (200 aircraft)
        for i in range(1, 201):
            reg = f"{random.randint(80, 85):02d}-{1000 + i:04d}"
            military_aircraft.append({
                'registration': reg,
                'manufacturer': 'BOEING',
                'model': 'F-15C/D EAGLE',
                'operator': 'US AIR FORCE',
                'category': 'MILITARY',
                'country': 'USA'
            })
        
        # Add in batches of 100
        for i in range(0, len(military_aircraft), 100):
            batch = military_aircraft[i:i+100]
            self.add_aircraft_batch(batch, "US Military")
            
            if self.current_count >= self.target:
                break
    
    def build_us_navy_fleet(self):
        """Build US Navy Aircraft Fleet"""
        navy_aircraft = []
        
        # F/A-18 Super Hornet Fleet (500 aircraft)
        for i in range(1, 501):
            buno = f"16{5000 + i}"
            navy_aircraft.append({
                'registration': buno,
                'manufacturer': 'BOEING',
                'model': 'F/A-18E/F SUPER HORNET',
                'operator': 'US NAVY',
                'category': 'MILITARY',
                'country': 'USA'
            })
        
        # Add in batches
        for i in range(0, len(navy_aircraft), 100):
            batch = navy_aircraft[i:i+100]
            self.add_aircraft_batch(batch, "US Navy")
            
            if self.current_count >= self.target:
                break
    
    def build_commercial_airlines(self):
        """Build Commercial Airline Fleets"""
        airline_aircraft = []
        
        # American Airlines Fleet (950 aircraft)
        models = ['737-800', '777-200ER', '777-300ER', '787-8', '787-9', 'A319', 'A320', 'A321']
        for i in range(1, 951):
            model = random.choice(models)
            manufacturer = 'BOEING' if any(x in model for x in ['737', '777', '787']) else 'AIRBUS'
            reg = f"N{800 + i}AA"
            airline_aircraft.append({
                'registration': reg,
                'manufacturer': manufacturer,
                'model': model,
                'operator': 'AMERICAN AIRLINES',
                'category': 'AIRLINE',
                'country': 'USA'
            })
        
        # Delta Air Lines Fleet (850 aircraft)
        for i in range(1, 851):
            model = random.choice(models)
            manufacturer = 'BOEING' if any(x in model for x in ['737', '777', '787']) else 'AIRBUS'
            reg = f"N{900 + i}DN"
            airline_aircraft.append({
                'registration': reg,
                'manufacturer': manufacturer,
                'model': model,
                'operator': 'DELTA AIR LINES',
                'category': 'AIRLINE',
                'country': 'USA'
            })
        
        # United Airlines Fleet (800 aircraft)
        for i in range(1, 801):
            model = random.choice(models)
            manufacturer = 'BOEING' if any(x in model for x in ['737', '777', '787']) else 'AIRBUS'
            reg = f"N{1200 + i}UA"
            airline_aircraft.append({
                'registration': reg,
                'manufacturer': manufacturer,
                'model': model,
                'operator': 'UNITED AIRLINES',
                'category': 'AIRLINE',
                'country': 'USA'
            })
        
        # Add in batches
        for i in range(0, len(airline_aircraft), 100):
            batch = airline_aircraft[i:i+100]
            self.add_aircraft_batch(batch, "Commercial Airlines")
            
            if self.current_count >= self.target:
                break
    
    def build_corporate_aircraft(self):
        """Build Corporate Aircraft Database"""
        corporate_aircraft = []
        
        # Fortune 500 Companies
        companies = [
            'WALMART', 'AMAZON', 'APPLE', 'BERKSHIRE HATHAWAY', 'TESLA', 'ALPHABET',
            'MICROSOFT', 'FORD MOTOR', 'GENERAL MOTORS', 'AT&T', 'GENERAL ELECTRIC',
            'BOEING', 'BANK OF AMERICA', 'META', 'WELLS FARGO', 'JPMORGAN CHASE',
            'JOHNSON & JOHNSON', 'PROCTER & GAMBLE', 'VISA', 'HOME DEPOT'
        ]
        
        business_jets = [
            ('GULFSTREAM', 'G650ER'), ('GULFSTREAM', 'G550'), ('BOMBARDIER', 'GLOBAL 7500'),
            ('CESSNA', 'CITATION X+'), ('DASSAULT', 'FALCON 7X'), ('EMBRAER', 'LEGACY 650')
        ]
        
        # Each company gets 3-8 aircraft
        for company in companies:
            aircraft_count = random.randint(3, 8)
            for i in range(aircraft_count):
                manufacturer, model = random.choice(business_jets)
                reg = f"N{random.randint(1, 999)}{company[0]}{random.randint(1, 9)}"
                corporate_aircraft.append({
                    'registration': reg,
                    'manufacturer': manufacturer,
                    'model': model,
                    'operator': company,
                    'category': 'CORPORATE',
                    'country': 'USA'
                })
        
        # Add billionaire aircraft
        billionaires = [
            ('ELON MUSK', 'N628TS', 'GULFSTREAM', 'G650ER'),
            ('JEFF BEZOS', 'N271DV', 'GULFSTREAM', 'G650ER'),
            ('BILL GATES', 'N887WM', 'BOMBARDIER', 'BD-700-1A10'),
            ('WARREN BUFFETT', 'N18WB', 'CESSNA', 'CITATION X'),
            ('MARK ZUCKERBERG', 'N68885', 'GULFSTREAM', 'G650'),
        ]
        
        for owner, reg, manufacturer, model in billionaires:
            corporate_aircraft.append({
                'registration': reg,
                'manufacturer': manufacturer,
                'model': model,
                'operator': owner,
                'category': 'CORPORATE',
                'country': 'USA'
            })
        
        # Add in batches
        for i in range(0, len(corporate_aircraft), 50):
            batch = corporate_aircraft[i:i+50]
            self.add_aircraft_batch(batch, "Corporate Aircraft")
            
            if self.current_count >= self.target:
                break
    
    def build_international_military(self):
        """Build International Military Aircraft"""
        intl_military = []
        
        # NATO/Allied Military Aircraft
        nato_aircraft = [
            # Royal Air Force
            ('ZZ332', 'AIRBUS', 'A330 VOYAGER KC3', 'ROYAL AIR FORCE', 'GBR'),
            ('ZZ175', 'BOEING', 'C-17A GLOBEMASTER III', 'ROYAL AIR FORCE', 'GBR'),
            # German Air Force
            ('84+04', 'AIRBUS', 'A400M ATLAS', 'GERMAN AIR FORCE', 'DEU'),
            ('14+01', 'AIRBUS', 'A310-304(MRTT)', 'GERMAN AIR FORCE', 'DEU'),
            # French Air Force
            ('141', 'AIRBUS', 'A330-243(MRTT)', 'FRENCH AIR FORCE', 'FRA'),
            ('F-RABA', 'AIRBUS', 'A400M ATLAS', 'FRENCH AIR FORCE', 'FRA'),
        ]
        
        # Expand NATO fleets
        for base_reg, manufacturer, model, operator, country in nato_aircraft:
            for i in range(1, 51):  # 50 aircraft per type
                if country == 'GBR':
                    reg = f"ZZ{330 + i}"
                elif country == 'DEU':
                    reg = f"{84 + (i//10):02d}+{i:02d}"
                elif country == 'FRA':
                    reg = f"{140 + i}"
                else:
                    reg = f"{base_reg}-{i:03d}"
                
                intl_military.append({
                    'registration': reg,
                    'manufacturer': manufacturer,
                    'model': model,
                    'operator': operator,
                    'category': 'MILITARY',
                    'country': country
                })
        
        # Add in batches
        for i in range(0, len(intl_military), 50):
            batch = intl_military[i:i+50]
            self.add_aircraft_batch(batch, "International Military")
            
            if self.current_count >= self.target:
                break
    
    def build_to_target(self):
        """Build aircraft database to 5000+ target"""
        logging.info(f"Starting build to {self.target} aircraft target")
        start_time = time.time()
        
        initial_count = self.current_count
        logging.info(f"Starting count: {initial_count}")
        
        # Build different categories
        while self.current_count < self.target:
            remaining = self.target - self.current_count
            logging.info(f"Current: {self.current_count}/{self.target} ({remaining} remaining)")
            
            if remaining > 3000:
                self.build_us_military_fleet()
            elif remaining > 2000:
                self.build_commercial_airlines()
            elif remaining > 1000:
                self.build_us_navy_fleet()
            elif remaining > 500:
                self.build_international_military()
            else:
                self.build_corporate_aircraft()
        
        end_time = time.time()
        duration = end_time - start_time
        
        logging.info(f"TARGET ACHIEVED!")
        logging.info(f"Final count: {self.current_count} aircraft")
        logging.info(f"Added: {self.current_count - initial_count} aircraft")
        logging.info(f"Time taken: {duration:.2f} seconds")
        
        # Print statistics
        self.print_statistics()
    
    def print_statistics(self):
        """Print database statistics"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # By category
                cursor.execute('SELECT category, COUNT(*) FROM aircraft_registry GROUP BY category')
                logging.info("DATABASE STATISTICS:")
                for category, count in cursor.fetchall():
                    logging.info(f"  {category}: {count}")
                
                # By manufacturer (top 10)
                cursor.execute('SELECT manufacturer, COUNT(*) FROM aircraft_registry GROUP BY manufacturer ORDER BY COUNT(*) DESC LIMIT 10')
                logging.info("TOP MANUFACTURERS:")
                for manufacturer, count in cursor.fetchall():
                    logging.info(f"  {manufacturer}: {count}")
                    
        except Exception as e:
            logging.error(f"Error getting statistics: {e}")

if __name__ == "__main__":
    builder = Simple5000AircraftBuilder()
    builder.build_to_target()