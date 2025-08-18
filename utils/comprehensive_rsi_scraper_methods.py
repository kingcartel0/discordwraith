#!/usr/bin/env python3
"""
Data extraction methods for comprehensive RSI scraper
"""

import re
import logging
from typing import Dict, List, Optional, Any
from bs4 import BeautifulSoup
from urllib.parse import urljoin

logger = logging.getLogger(__name__)

class RSIDataExtractorMethods:
    """Methods for extracting ship data from RSI HTML"""
    
    def _extract_ship_id(self, url: str) -> str:
        """Extract unique ship ID from URL"""
        parts = url.strip('/').split('/')
        if len(parts) >= 2:
            return f"{parts[-2]}_{parts[-1]}"
        return url.split('/')[-1] or "unknown_ship"
    
    def _extract_ship_name(self, soup: BeautifulSoup) -> str:
        """Extract ship name from various selectors"""
        selectors = [
            'h1.ship-title',
            'h1.item-title', 
            'h1.pledge-title',
            '.ship-name',
            '.item-name',
            'h1',
            '.title',
            '[data-ship-name]'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                name = element.get_text(strip=True)
                if name and name not in ['', 'N/A', 'TBD']:
                    return name
        
        return "Unknown Ship"
    
    def _extract_manufacturer(self, soup: BeautifulSoup) -> str:
        """Extract manufacturer name"""
        selectors = [
            '.manufacturer',
            '.ship-manufacturer',
            '[data-manufacturer]',
            '.brand'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        # Try to extract from ship name or description
        text = soup.get_text()
        manufacturers = [
            'Aegis', 'Anvil', 'Argo', 'Banu', 'Crusader', 'Drake',
            'Esperia', 'Gatac', 'Kruger', 'MISC', 'Origin', 'RSI',
            'Vanduul', 'Xi\'an', 'Consolidated Outland'
        ]
        
        for manufacturer in manufacturers:
            if manufacturer.lower() in text.lower():
                return manufacturer
        
        return "Unknown"
    
    def _extract_focus(self, soup: BeautifulSoup) -> str:
        """Extract ship focus/role"""
        selectors = [
            '.focus',
            '.ship-focus',
            '.role',
            '.ship-role',
            '[data-focus]'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        return None
    
    def _extract_role(self, soup: BeautifulSoup) -> str:
        """Extract ship role"""
        selectors = [
            '.role',
            '.ship-role',
            '.category',
            '[data-role]'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        return None
    
    def _extract_size(self, soup: BeautifulSoup) -> str:
        """Extract ship size category"""
        selectors = [
            '.size',
            '.ship-size',
            '[data-size]'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        # Try to determine from dimensions or description
        text = soup.get_text().lower()
        if 'capital' in text:
            return 'Capital'
        elif 'large' in text:
            return 'Large'
        elif 'medium' in text:
            return 'Medium'
        elif 'small' in text:
            return 'Small'
        
        return None
    
    def _extract_type(self, soup: BeautifulSoup) -> str:
        """Extract ship type"""
        selectors = [
            '.type',
            '.ship-type',
            '.vehicle-type',
            '[data-type]'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        return "Ship"
    
    def _extract_description(self, soup: BeautifulSoup) -> str:
        """Extract full ship description"""
        selectors = [
            '.description',
            '.ship-description',
            '.overview',
            '.details'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        return None
    
    def _extract_short_description(self, soup: BeautifulSoup) -> str:
        """Extract short ship description"""
        selectors = [
            '.short-description',
            '.summary',
            '.excerpt'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        return None
    
    def _extract_technical_overview(self, soup: BeautifulSoup) -> str:
        """Extract technical overview"""
        selectors = [
            '.technical-overview',
            '.tech-specs',
            '.specifications'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        return None
    
    def _extract_price(self, soup: BeautifulSoup) -> float:
        """Extract ship price"""
        selectors = [
            '.price',
            '.cost',
            '.amount',
            '[data-price]'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                price_text = element.get_text(strip=True)
                price = self._parse_price(price_text)
                if price:
                    return price
        
        return None
    
    def _extract_original_price(self, soup: BeautifulSoup) -> float:
        """Extract original/MSRP price"""
        selectors = [
            '.original-price',
            '.msrp',
            '.regular-price'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                price_text = element.get_text(strip=True)
                return self._parse_price(price_text)
        
        return None
    
    def _extract_warbond_price(self, soup: BeautifulSoup) -> float:
        """Extract warbond price"""
        selectors = [
            '.warbond-price',
            '.warbond',
            '.discounted-price'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                price_text = element.get_text(strip=True)
                return self._parse_price(price_text)
        
        return None
    
    def _parse_price(self, price_text: str) -> Optional[float]:
        """Parse price from text"""
        if not price_text:
            return None
        
        # Remove currency symbols and extract numbers
        price_match = re.search(r'[\d,]+\.?\d*', price_text.replace(',', ''))
        if price_match:
            try:
                return float(price_match.group())
            except ValueError:
                pass
        
        return None
    
    def _extract_availability(self, soup: BeautifulSoup) -> str:
        """Extract availability status"""
        selectors = [
            '.availability',
            '.status',
            '.stock-status'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        return "Available"
    
    def _extract_concept_status(self, soup: BeautifulSoup) -> bool:
        """Check if ship is in concept"""
        text = soup.get_text().lower()
        concept_indicators = ['concept', 'in development', 'coming soon']
        return any(indicator in text for indicator in concept_indicators)
    
    def _extract_flight_ready_status(self, soup: BeautifulSoup) -> bool:
        """Check if ship is flight ready"""
        text = soup.get_text().lower()
        ready_indicators = ['flight ready', 'flyable', 'available now']
        return any(indicator in text for indicator in ready_indicators)
    
    def _extract_limited_status(self, soup: BeautifulSoup) -> bool:
        """Check if ship is limited availability"""
        text = soup.get_text().lower()
        limited_indicators = ['limited', 'exclusive', 'rare']
        return any(indicator in text for indicator in limited_indicators)
    
    def _extract_lti_status(self, soup: BeautifulSoup) -> bool:
        """Check if ship includes LTI"""
        text = soup.get_text().lower()
        return 'lti' in text or 'lifetime insurance' in text
    
    def _extract_insurance_months(self, soup: BeautifulSoup) -> int:
        """Extract insurance months"""
        text = soup.get_text()
        insurance_match = re.search(r'(\d+)\s*month[s]?\s*insurance', text, re.IGNORECASE)
        if insurance_match:
            return int(insurance_match.group(1))
        
        return None
    
    def _extract_dimension(self, soup: BeautifulSoup, dimension_type: str) -> float:
        """Extract ship dimensions (length, beam, height)"""
        selectors = [
            f'.{dimension_type}',
            f'.dimension-{dimension_type}',
            f'[data-{dimension_type}]'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                dim_text = element.get_text(strip=True)
                dim_match = re.search(r'(\d+\.?\d*)', dim_text)
                if dim_match:
                    return float(dim_match.group(1))
        
        # Look in specs tables
        specs_text = soup.get_text()
        pattern = rf'{dimension_type}:?\s*(\d+\.?\d*)\s*m'
        match = re.search(pattern, specs_text, re.IGNORECASE)
        if match:
            return float(match.group(1))
        
        return None
    
    def _extract_mass(self, soup: BeautifulSoup) -> float:
        """Extract ship mass"""
        text = soup.get_text()
        mass_patterns = [
            r'mass:?\s*(\d+\.?\d*)\s*kg',
            r'weight:?\s*(\d+\.?\d*)\s*kg'
        ]
        
        for pattern in mass_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return float(match.group(1))
        
        return None
    
    def _extract_cargo_capacity(self, soup: BeautifulSoup) -> int:
        """Extract cargo capacity"""
        text = soup.get_text()
        cargo_patterns = [
            r'cargo:?\s*(\d+)\s*scu',
            r'cargo capacity:?\s*(\d+)',
            r'(\d+)\s*scu'
        ]
        
        for pattern in cargo_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return int(match.group(1))
        
        return None
    
    def _extract_fuel_capacity(self, soup: BeautifulSoup) -> int:
        """Extract fuel capacity"""
        text = soup.get_text()
        fuel_match = re.search(r'fuel:?\s*(\d+)', text, re.IGNORECASE)
        if fuel_match:
            return int(fuel_match.group(1))
        
        return None
    
    def _extract_quantum_fuel_capacity(self, soup: BeautifulSoup) -> int:
        """Extract quantum fuel capacity"""
        text = soup.get_text()
        qfuel_match = re.search(r'quantum fuel:?\s*(\d+)', text, re.IGNORECASE)
        if qfuel_match:
            return int(qfuel_match.group(1))
        
        return None
    
    def _extract_crew(self, soup: BeautifulSoup, crew_type: str) -> int:
        """Extract crew information (min/max)"""
        text = soup.get_text()
        patterns = [
            rf'{crew_type} crew:?\s*(\d+)',
            rf'crew {crew_type}:?\s*(\d+)',
            rf'{crew_type}:?\s*(\d+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return int(match.group(1))
        
        return None
    
    def _extract_speed(self, soup: BeautifulSoup, speed_type: str) -> int:
        """Extract speed information"""
        text = soup.get_text()
        patterns = [
            rf'{speed_type}:?\s*(\d+)\s*m/s',
            rf'{speed_type} speed:?\s*(\d+)',
            rf'max {speed_type}:?\s*(\d+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return int(match.group(1))
        
        return None
    
    def _extract_maneuverability(self, soup: BeautifulSoup, axis: str) -> float:
        """Extract maneuverability data"""
        text = soup.get_text()
        pattern = rf'{axis}:?\s*(\d+\.?\d*)'
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return float(match.group(1))
        
        return None
    
    def _extract_shields(self, soup: BeautifulSoup) -> int:
        """Extract shield HP"""
        text = soup.get_text()
        shield_patterns = [
            r'shield:?\s*(\d+)\s*hp',
            r'shields:?\s*(\d+)',
            r'shield hp:?\s*(\d+)'
        ]
        
        for pattern in shield_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return int(match.group(1))
        
        return None
    
    def _extract_hull_hp(self, soup: BeautifulSoup) -> int:
        """Extract hull HP"""
        text = soup.get_text()
        hull_patterns = [
            r'hull:?\s*(\d+)\s*hp',
            r'hull hp:?\s*(\d+)',
            r'armor:?\s*(\d+)'
        ]
        
        for pattern in hull_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return int(match.group(1))
        
        return None
    
    def _extract_holoviewer_url(self, soup: BeautifulSoup) -> str:
        """Extract holoviewer URL"""
        selectors = [
            'a[href*="holoviewer"]',
            '[data-holoviewer]',
            '.holoviewer-link'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                href = element.get('href') or element.get('data-holoviewer')
                if href:
                    return urljoin("https://robertsspaceindustries.com", href)
        
        return None
    
    def _extract_primary_image(self, soup: BeautifulSoup) -> str:
        """Extract primary ship image"""
        selectors = [
            '.ship-image img',
            '.primary-image img',
            '.hero-image img',
            '.main-image img',
            'img[src*="ship"]'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                src = element.get('src') or element.get('data-src')
                if src:
                    return urljoin("https://robertsspaceindustries.com", src)
        
        return None
    
    def _extract_thumbnail(self, soup: BeautifulSoup) -> str:
        """Extract thumbnail image"""
        selectors = [
            '.thumbnail img',
            '.thumb img',
            'img[src*="thumb"]'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                src = element.get('src') or element.get('data-src')
                if src:
                    return urljoin("https://robertsspaceindustries.com", src)
        
        return None
    
    async def _extract_all_images(self, session, soup: BeautifulSoup, base_url: str) -> List[Dict[str, Any]]:
        """Extract ALL ship images"""
        images = []
        
        # Find all image elements
        img_elements = soup.find_all('img')
        
        for img in img_elements:
            src = img.get('src') or img.get('data-src')
            if src and self._is_ship_image(src):
                image_data = {
                    'url': urljoin(base_url, src),
                    'type': self._classify_image_type(src, img),
                    'title': img.get('alt') or img.get('title'),
                    'width': self._parse_int(img.get('width')),
                    'height': self._parse_int(img.get('height'))
                }
                images.append(image_data)
        
        # Look for gallery/carousel images
        gallery_images = await self._extract_gallery_images(session, soup, base_url)
        images.extend(gallery_images)
        
        return images
    
    def _is_ship_image(self, src: str) -> bool:
        """Check if image is related to the ship"""
        if not src:
            return False
        
        # Include ship-related images
        ship_indicators = [
            'ship', 'vehicle', 'pledge', 'store', 'media',
            'gallery', 'screenshot', 'concept'
        ]
        
        # Exclude non-ship images
        exclude_patterns = [
            'logo', 'icon', 'button', 'ui', 'background',
            'avatar', 'banner', 'header', 'footer'
        ]
        
        src_lower = src.lower()
        
        # Must have ship indicators
        has_ship_indicator = any(indicator in src_lower for indicator in ship_indicators)
        
        # Must not have exclude patterns
        has_exclude_pattern = any(pattern in src_lower for pattern in exclude_patterns)
        
        return has_ship_indicator and not has_exclude_pattern
    
    def _classify_image_type(self, src: str, img_element) -> str:
        """Classify image type"""
        src_lower = src.lower()
        
        if 'thumb' in src_lower:
            return 'thumbnail'
        elif 'gallery' in src_lower:
            return 'gallery'
        elif 'concept' in src_lower:
            return 'concept'
        elif 'screenshot' in src_lower:
            return 'screenshot'
        elif 'hero' in src_lower:
            return 'hero'
        else:
            return 'general'
    
    def _parse_int(self, value) -> Optional[int]:
        """Parse integer from string"""
        if value:
            try:
                return int(value)
            except ValueError:
                pass
        return None
    
    async def _extract_gallery_images(self, session, soup: BeautifulSoup, base_url: str) -> List[Dict[str, Any]]:
        """Extract images from galleries and carousels"""
        gallery_images = []
        
        # Look for gallery containers
        gallery_selectors = [
            '.gallery',
            '.carousel',
            '.slider',
            '.image-gallery',
            '[data-gallery]'
        ]
        
        for selector in gallery_selectors:
            galleries = soup.select(selector)
            for gallery in galleries:
                imgs = gallery.find_all('img')
                for img in imgs:
                    src = img.get('src') or img.get('data-src')
                    if src and self._is_ship_image(src):
                        image_data = {
                            'url': urljoin(base_url, src),
                            'type': 'gallery',
                            'title': img.get('alt') or img.get('title'),
                            'width': self._parse_int(img.get('width')),
                            'height': self._parse_int(img.get('height'))
                        }
                        gallery_images.append(image_data)
        
        return gallery_images
    
    def _extract_hardpoints(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract hardpoint information"""
        hardpoints = []
        
        # Look for hardpoint tables or lists
        hardpoint_sections = soup.select('.hardpoints, .weapons, .loadout')
        
        for section in hardpoint_sections:
            # Parse hardpoint data from tables
            rows = section.find_all('tr')
            for row in rows:
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 2:
                    hardpoint_data = {
                        'name': cells[0].get_text(strip=True),
                        'type': cells[1].get_text(strip=True) if len(cells) > 1 else None,
                        'size': cells[2].get_text(strip=True) if len(cells) > 2 else None,
                        'quantity': self._parse_int(cells[3].get_text(strip=True)) if len(cells) > 3 else 1
                    }
                    hardpoints.append(hardpoint_data)
        
        return hardpoints
    
    def _extract_variants(self, soup: BeautifulSoup) -> List[str]:
        """Extract ship variants"""
        variants = []
        
        # Look for variant links or mentions
        variant_selectors = [
            'a[href*="variant"]',
            '.variant-link',
            '.ship-variant'
        ]
        
        for selector in variant_selectors:
            elements = soup.select(selector)
            for element in elements:
                variant_name = element.get_text(strip=True)
                if variant_name:
                    variants.append(variant_name)
        
        return variants