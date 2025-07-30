import requests
import asyncio
import logging
import re
from bs4 import BeautifulSoup
from typing import Optional, Dict, List, Any
import trafilatura
from config import Config
import aiohttp

logger = logging.getLogger(__name__)

class StarCitizenVerifier:
    """Handles Star Citizen organization membership verification"""

    def __init__(self):
        self.config = Config()
        self.session = requests.Session()
        self.session.headers.update(self.config.HEADERS)
        self.headers = self.config.HEADERS  #for aiohttp

        # Cache for organization SIDs
        self._org_sid_cache = {}

    async def get_profile_info(self, rsi_handle: str) -> Optional[Dict[str, Any]]:
        """Get profile information for verification display"""
        try:
            profile_url = f"https://robertsspaceindustries.com/citizens/{rsi_handle}"

            async with aiohttp.ClientSession() as session:
                async with session.get(profile_url, headers=self.headers, timeout=aiohttp.ClientTimeout(total=30)) as response:
                    if response.status != 200:
                        return None

                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')

                    # Extract profile information
                    profile_info = {}

                    # Display name
                    display_name_elem = soup.find('div', class_='info')
                    if display_name_elem:
                        name_elem = display_name_elem.find('p', class_='entry')
                        if name_elem:
                            profile_info['display_name'] = name_elem.get_text(strip=True)

                    # Avatar
                    avatar_elem = soup.find('div', class_='thumb')
                    if avatar_elem:
                        img_elem = avatar_elem.find('img')
                        if img_elem and img_elem.get('src'):
                            avatar_url = img_elem['src']
                            if not avatar_url.startswith('http'):
                                avatar_url = f"https://robertsspaceindustries.com{avatar_url}"
                            profile_info['avatar_url'] = avatar_url

                    # Enlisted date
                    enlisted_elem = soup.find('p', class_='entry', string=lambda text: text and 'Enlisted' in text)
                    if enlisted_elem:
                        profile_info['enlisted_date'] = enlisted_elem.get_text(strip=True)

                    return profile_info if profile_info else None

        except Exception as e:
            logger.error(f"Error getting profile info for {rsi_handle}: {e}")
            return None

    async def verify_membership(self, sc_handle: str, org_name: str) -> bool:
        """
        Verify if a Star Citizen handle is a member of the specified organization

        Args:
            sc_handle: Star Citizen handle to verify
            org_name: Organization name to check membership against

        Returns:
            bool: True if user is a member, False otherwise
        """
        try:
            # First, get the organization SID
            org_sid = await self._get_organization_sid(org_name)
            if not org_sid:
                logger.error(f"Could not find organization SID for: {org_name}")
                return False

            # Check membership in the organization
            is_member = await self._check_membership_in_org(sc_handle, org_sid)
            return is_member

        except Exception as e:
            logger.error(f"Error verifying membership for {sc_handle} in {org_name}: {str(e)}")
            return False

    async def _get_organization_sid(self, org_name: str) -> Optional[str]:
        """
        Get the organization SID (internal identifier) from the organization name

        Args:
            org_name: Organization name

        Returns:
            Optional[str]: Organization SID if found, None otherwise
        """
        # Check cache first
        if org_name in self._org_sid_cache:
            return self._org_sid_cache[org_name]

        try:
            # Search for the organization
            search_url = self.config.get_org_search_url(org_name)

            response = await asyncio.get_event_loop().run_in_executor(
                None, 
                lambda: self.session.get(search_url, timeout=self.config.REQUEST_TIMEOUT)
            )

            if response.status_code != 200:
                logger.error(f"Failed to search for organization {org_name}: HTTP {response.status_code}")
                return None

            soup = BeautifulSoup(response.content, 'html.parser')

            # Look for organization links in search results
            org_links = soup.find_all('a', href=re.compile(r'/orgs/[A-Z0-9]+'))

            for link in org_links:
                # Check if this is the organization we're looking for
                org_name_element = link.find(class_='name') or link.find(class_='title')
                if org_name_element and org_name.lower() in org_name_element.get_text().lower():
                    # Extract SID from href
                    href = link.get('href')
                    sid_match = re.search(r'/orgs/([A-Z0-9]+)', href)
                    if sid_match:
                        org_sid = sid_match.group(1)
                        self._org_sid_cache[org_name] = org_sid
                        logger.info(f"Found organization SID for {org_name}: {org_sid}")
                        return org_sid

            # If not found in search results, try direct access with org name as SID
            # Some organizations use their name as SID
            potential_sid = org_name.upper().replace(' ', '')
            if await self._validate_org_sid(potential_sid):
                self._org_sid_cache[org_name] = potential_sid
                return potential_sid

            logger.warning(f"Could not find organization SID for: {org_name}")
            return None

        except Exception as e:
            logger.error(f"Error getting organization SID for {org_name}: {str(e)}")
            return None

    async def _validate_org_sid(self, org_sid: str) -> bool:
        """
        Validate if an organization SID exists by trying to access its page

        Args:
            org_sid: Organization SID to validate

        Returns:
            bool: True if SID is valid, False otherwise
        """
        try:
            org_url = f"{self.config.RSI_BASE_URL}/orgs/{org_sid}"

            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.session.head(org_url, timeout=self.config.REQUEST_TIMEOUT)
            )

            return response.status_code == 200

        except Exception:
            return False

    async def _check_membership_in_org(self, sc_handle: str, org_sid: str) -> bool:
        """
        Check if a Star Citizen handle is a member of the organization

        Args:
            sc_handle: Star Citizen handle to check
            org_sid: Organization SID

        Returns:
            bool: True if user is a member, False otherwise
        """
        try:
            # Get organization members page
            members_url = self.config.get_org_members_url(org_sid)

            # Try multiple pages as organizations can have many members
            page = 1
            max_pages = 10  # Reasonable limit to prevent infinite loops

            while page <= max_pages:
                page_url = f"{members_url}?page={page}"

                response = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: self.session.get(page_url, timeout=self.config.REQUEST_TIMEOUT)
                )

                if response.status_code != 200:
                    logger.error(f"Failed to get members page {page} for org {org_sid}: HTTP {response.status_code}")
                    break

                # Parse the page content
                soup = BeautifulSoup(response.content, 'html.parser')

                # Look for member handles in various possible locations
                member_elements = (
                    soup.find_all(class_='nick') + 
                    soup.find_all(class_='handle') + 
                    soup.find_all('a', href=re.compile(r'/citizens/[^/]+')) +
                    soup.find_all(attrs={'data-handle': True})
                )

                # Check if our handle is in this page
                for element in member_elements:
                    # Get handle from different possible sources
                    handle = None
                    if element.get('data-handle'):
                        handle = element.get('data-handle')
                    elif element.get_text():
                        handle = element.get_text().strip()
                    elif element.get('href'):
                        # Extract handle from URL
                        href = element.get('href')
                        handle_match = re.search(r'/citizens/([^/]+)', href)
                        if handle_match:
                            handle = handle_match.group(1)

                    if handle and handle.lower() == sc_handle.lower():
                        logger.info(f"Found {sc_handle} as member of organization {org_sid}")
                        return True

                # Check if there are more pages
                next_page_link = soup.find('a', string='Next') or soup.find('a', class_='next')
                if not next_page_link:
                    break

                page += 1

            # If we reach here, handle was not found
            logger.info(f"Handle {sc_handle} not found in organization {org_sid}")
            return False

        except Exception as e:
            logger.error(f"Error checking membership for {sc_handle} in org {org_sid}: {str(e)}")
            return False

    async def get_organization_info(self, org_name: str) -> Optional[Dict]:
        """
        Get information about an organization

        Args:
            org_name: Organization name

        Returns:
            Optional[Dict]: Organization information if found, None otherwise
        """
        try:
            org_sid = await self._get_organization_sid(org_name)
            if not org_sid:
                return None

            org_url = f"{self.config.RSI_BASE_URL}/orgs/{org_sid}"

            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.session.get(org_url, timeout=self.config.REQUEST_TIMEOUT)
            )

            if response.status_code != 200:
                return None

            # Extract text content using trafilatura
            text_content = trafilatura.extract(response.content)

            soup = BeautifulSoup(response.content, 'html.parser')

            # Try to extract basic organization info
            org_info = {
                'sid': org_sid,
                'name': org_name,
                'url': org_url,
                'text_content': text_content
            }

            # Try to find member count
            member_count_element = soup.find(string=re.compile(r'\d+\s+members?', re.IGNORECASE))
            if member_count_element:
                count_match = re.search(r'(\d+)', member_count_element)
                if count_match:
                    org_info['member_count'] = int(count_match.group(1))

            return org_info

        except Exception as e:
            logger.error(f"Error getting organization info for {org_name}: {str(e)}")
            return None

    async def check_profile_biography(self, sc_handle: str, verification_code: str) -> bool:
        """
        Check if a Star Citizen profile biography/signature contains the verification code

        Args:
            sc_handle: Star Citizen handle to check
            verification_code: The verification code to look for

        Returns:
            bool: True if code is found in biography/signature, False otherwise
        """
        try:
            # Construct profile URL
            profile_url = f"{self.config.RSI_BASE_URL}/citizens/{sc_handle}"

            logger.info(f"Checking profile biography/signature for {sc_handle} at {profile_url}")

            # Fetch the profile page using requests for more control
            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.session.get(profile_url, timeout=self.config.REQUEST_TIMEOUT)
            )

            if response.status_code != 200:
                logger.warning(f"Could not fetch profile page for {sc_handle}: HTTP {response.status_code}")
                return False

            # Parse the HTML content
            soup = BeautifulSoup(response.content, 'html.parser')

            # Look for bio/signature sections specifically
            bio_found = False
            bio_sections = []

            # Common selectors for bio/signature sections on RSI profiles
            bio_selectors = [
                '.bio',
                '.biography', 
                '.user-bio',
                '.profile-bio',
                '.signature',
                '.user-signature',
                '.profile-signature',
                '[class*="bio"]',
                '[class*="signature"]',
                '.profile-content .text',
                '.citizen-bio',
                '.citizen-signature'
            ]

            # Search for bio content in various possible locations
            for selector in bio_selectors:
                elements = soup.select(selector)
                for element in elements:
                    if element and element.get_text(strip=True):
                        bio_text = element.get_text(strip=True)
                        bio_sections.append(bio_text)
                        logger.info(f"Found bio section: {bio_text[:100]}...")

            # Also check for any text areas that might contain bio information
            text_areas = soup.find_all(['div', 'p', 'span'], class_=lambda x: x and any(
                bio_term in str(x).lower() for bio_term in ['bio', 'signature', 'about', 'description']
            ))

            for area in text_areas:
                if area and area.get_text(strip=True):
                    bio_text = area.get_text(strip=True)
                    bio_sections.append(bio_text)
                    logger.info(f"Found potential bio area: {bio_text[:100]}...")

            # Check if verification code is in any of the bio sections
            for bio_text in bio_sections:
                if verification_code in bio_text:
                    logger.info(f"Verification code {verification_code} found in {sc_handle}'s profile bio/signature")
                    return True

            # If no specific bio sections found, fall back to general content extraction
            if not bio_sections:
                logger.info(f"No specific bio sections found, checking general profile content")
                text_content = trafilatura.extract(response.text)
                if text_content and verification_code in text_content:
                    logger.info(f"Verification code {verification_code} found in {sc_handle}'s general profile content")
                    return True

            # Enhanced debugging - check for any CARTEL codes in the profile
            all_profile_text = ' '.join(bio_sections)
            cartel_codes = []
            import re
            cartel_pattern = r'CARTEL-\d{10}'
            found_codes = re.findall(cartel_pattern, all_profile_text)

            if found_codes:
                logger.warning(f"Found other CARTEL codes in {sc_handle}'s profile: {found_codes}, but expected: {verification_code}")
            else:
                logger.info(f"No CARTEL codes found in {sc_handle}'s profile")

            logger.info(f"Verification code {verification_code} not found in {sc_handle}'s profile bio/signature")
            return False

        except Exception as e:
            logger.error(f"Error checking profile biography for {sc_handle}: {str(e)}")
            return False

    async def get_citizen_profile_url(self, sc_handle: str) -> str:
        """
        Get the direct URL to a Star Citizen citizen profile

        Args:
            sc_handle: Star Citizen handle

        Returns:
            str: Profile URL
        """
        return f"{self.config.RSI_BASE_URL}/citizens/{sc_handle}"

    async def get_citizen_basic_info(self, sc_handle: str) -> dict:
        """
        Get basic citizen profile information for confirmation

        Args:
            sc_handle: Star Citizen handle

        Returns:
            dict: Basic profile information or None if not found
        """
        try:
            profile_url = f"{self.config.RSI_BASE_URL}/citizens/{sc_handle}"

            # Fetch the profile page
            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.session.get(profile_url, timeout=self.config.REQUEST_TIMEOUT)
            )

            if response.status_code != 200:
                logger.warning(f"Could not fetch profile for {sc_handle}: HTTP {response.status_code}")
                return None

            # Parse the HTML content
            soup = BeautifulSoup(response.content, 'html.parser')

            # Initialize profile info
            profile_info = {
                'rsi_handle': sc_handle,
                'profile_url': profile_url
            }

            # Try to extract display name
            display_name_selectors = [
                '.profile-name',
                '.citizen-name',
                'h1.name',
                '.info .name',
                '[data-label="Name"]'
            ]

            for selector in display_name_selectors:
                element = soup.select_one(selector)
                if element:
                    profile_info['display_name'] = element.get_text(strip=True)
                    break

            # Try to extract organization
            org_selectors = [
                '.org-name',
                '.organization',
                '[data-label="Organization"]',
                '.org-info .name',
                '.citizen-org'
            ]

            for selector in org_selectors:
                element = soup.select_one(selector)
                if element:
                    profile_info['organization'] = element.get_text(strip=True)
                    break

            # Try to extract join date
            date_selectors = [
                '.join-date',
                '.citizen-since',
                '[data-label="Enlisted"]',
                '.enlisted-date'
            ]

            for selector in date_selectors:
                element = soup.select_one(selector)
                if element:
                    profile_info['join_date'] = element.get_text(strip=True)
                    break

            logger.info(f"Retrieved basic profile info for {sc_handle}: {list(profile_info.keys())}")
            return profile_info

        except Exception as e:
            logger.error(f"Error getting basic profile info for {sc_handle}: {e}")
            return None

    async def verify_user_with_code(self, sc_handle: str, verification_code: str, org_name: str) -> tuple[bool, str]:
        """
        Verify a user by checking both their profile biography for the verification code
        and their organization membership

        Args:
            sc_handle: Star Citizen handle to verify
            verification_code: The verification code to look for in their profile
            org_name: Organization name to check membership against

        Returns:
            tuple[bool, str]: (is_verified, message)
        """
        try:
            # Step 0: Basic connectivity check
            profile_url = f"{self.config.RSI_BASE_URL}/citizens/{sc_handle}"
            try:
                response = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: self.session.get(profile_url, timeout=self.config.REQUEST_TIMEOUT)
                )
                if response.status_code == 404:
                    return False, f"Star Citizen handle '{sc_handle}' not found. Please check the spelling and try again."
                elif response.status_code == 403:
                    return False, f"Profile for '{sc_handle}' is private or access denied. Please make your profile public during verification."
                elif response.status_code != 200:
                    return False, f"Unable to access profile for '{sc_handle}' (HTTP {response.status_code}). Please try again later."
            except Exception as e:
                return False, f"Failed to connect to RSI website. Please check your internet connection and try again."

            # Step 1: Check if verification code is in their profile biography
            logger.info(f"Checking verification code {verification_code} in {sc_handle}'s profile")
            code_in_bio = await self.check_profile_biography(sc_handle, verification_code)

            if not code_in_bio:
                # Enhanced error message with specific guidance
                return False, (
                    f"Verification code '{verification_code}' not found in your RSI profile.\n\n"
                    f"**Please ensure:**\n"
                    f"• The code is added to your profile's **biography** or **signature** section\n"
                    f"• You've **saved** your profile changes\n"
                    f"• Your profile is set to **public** (not private)\n"
                    f"• You're using the exact handle: `{sc_handle}`\n\n"
                    f"Visit your profile: https://robertsspaceindustries.com/citizens/{sc_handle}"
                )

            logger.info(f"Verification code found in {sc_handle}'s profile, checking organization membership")

            # Step 2: Check organization membership
            is_member = await self.verify_membership(sc_handle, org_name)

            if not is_member:
                return False, (
                    f"Handle '{sc_handle}' is not a member of organization '{org_name}'.\n\n"
                    f"**To fix this:**\n"
                    f"• Join the {org_name} organization first\n"
                    f"• Wait a few minutes for membership to sync\n"
                    f"• Then try verification again\n\n"
                    f"Organization link: https://robertsspaceindustries.com/orgs/CARTELPMC"
                )

            logger.info(f"Successfully verified {sc_handle} for organization {org_name}")
            return True, f"Successfully verified membership in {org_name}"

        except Exception as e:
            logger.error(f"Error in verify_user_with_code for {sc_handle}: {str(e)}")
            return False, f"An error occurred during verification: {str(e)}"