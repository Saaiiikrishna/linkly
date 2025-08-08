import asyncio
import json
import time
import random
import os
from typing import Dict, List, Optional, Any
from urllib.parse import urlparse, parse_qs, urlencode, quote_plus
from loguru import logger
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException
from fake_useragent import UserAgent

class LinkedInScraper:
    """Advanced LinkedIn scraper with profile extraction and search capabilities"""

    def __init__(self):
        self.driver = None
        self.wait = None
        self.user_agent = UserAgent()
        self.session_cookies = None
        self.is_logged_in = False
        self.login_attempts = 0
        self.max_login_attempts = 3
        self.session_file = "linkedin_session.json"
        self.profiles_scraped = 0
        self.max_profiles_per_session = 50  # Avoid rate limiting

        # Retry and error handling configuration
        self.max_retries = 3
        self.retry_delay = 2
        self.page_load_timeout = 30
        self.element_wait_timeout = 15

        # Rate limiting configuration
        self.min_delay_between_requests = 2
        self.max_delay_between_requests = 5
        self.min_delay_between_profiles = 1
        self.max_delay_between_profiles = 3

        # Error tracking
        self.consecutive_errors = 0
        self.max_consecutive_errors = 5
        self.last_error_time = None
        self.error_cooldown_period = 300  # 5 minutes

        # Validation patterns
        self.email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        self.phone_pattern = r'(\+\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
        self.linkedin_profile_pattern = r'https?://(?:www\.)?linkedin\.com/in/[a-zA-Z0-9-]+/?'

    def _retry_on_failure(self, max_retries=None, delay=None):
        """Decorator for retrying failed operations"""
        def decorator(func):
            async def wrapper(*args, **kwargs):
                retries = max_retries or self.max_retries
                retry_delay = delay or self.retry_delay

                for attempt in range(retries + 1):
                    try:
                        result = await func(*args, **kwargs)
                        if attempt > 0:
                            logger.info(f"{func.__name__} succeeded on attempt {attempt + 1}")
                        return result
                    except Exception as e:
                        if attempt == retries:
                            logger.error(f"{func.__name__} failed after {retries + 1} attempts: {e}")
                            raise

                        logger.warning(f"{func.__name__} attempt {attempt + 1} failed: {e}. Retrying in {retry_delay}s...")
                        await asyncio.sleep(retry_delay)
                        retry_delay *= 1.5  # Exponential backoff

                return None
            return wrapper
        return decorator

    async def _handle_error(self, error: Exception, context: str = ""):
        """Centralized error handling with cooldown logic"""
        self.consecutive_errors += 1
        self.last_error_time = time.time()

        error_msg = f"Error in {context}: {str(error)}"
        logger.error(error_msg)

        # Check if we need to enter cooldown mode
        if self.consecutive_errors >= self.max_consecutive_errors:
            logger.warning(f"Too many consecutive errors ({self.consecutive_errors}). Entering cooldown mode for {self.error_cooldown_period}s")
            await asyncio.sleep(self.error_cooldown_period)
            self.consecutive_errors = 0

        # Check for specific error types
        if "rate limit" in str(error).lower() or "too many requests" in str(error).lower():
            logger.warning("Rate limiting detected. Increasing delays...")
            self.min_delay_between_requests *= 2
            self.max_delay_between_requests *= 2
            await asyncio.sleep(random.uniform(30, 60))

        elif "captcha" in str(error).lower() or "challenge" in str(error).lower():
            logger.warning("CAPTCHA/challenge detected. Manual intervention may be required.")
            return False

        elif "login" in str(error).lower() or "authentication" in str(error).lower():
            logger.warning("Authentication error detected. May need to re-login.")
            self.is_logged_in = False
            return False

        return True

    def _reset_error_state(self):
        """Reset error tracking when operations succeed"""
        if self.consecutive_errors > 0:
            logger.info(f"Resetting error state after {self.consecutive_errors} consecutive errors")
            self.consecutive_errors = 0
            # Gradually reduce delays back to normal
            self.min_delay_between_requests = max(2, self.min_delay_between_requests * 0.8)
            self.max_delay_between_requests = max(5, self.max_delay_between_requests * 0.8)

    async def _smart_delay(self, min_delay=None, max_delay=None):
        """Intelligent delay with jitter and error-based adjustment"""
        min_d = min_delay or self.min_delay_between_requests
        max_d = max_delay or self.max_delay_between_requests

        # Increase delays if we've had recent errors
        if self.consecutive_errors > 0:
            multiplier = 1 + (self.consecutive_errors * 0.5)
            min_d *= multiplier
            max_d *= multiplier

        delay = random.uniform(min_d, max_d)
        logger.debug(f"Smart delay: {delay:.2f}s (errors: {self.consecutive_errors})")
        await asyncio.sleep(delay)

    def _validate_profile_data(self, profile_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and clean profile data"""
        if not profile_data:
            return {}

        validated = {}

        # Validate name
        name = profile_data.get('name', '').strip()
        if name and len(name) > 1 and not name.isdigit():
            validated['name'] = name

        # Validate email
        email = profile_data.get('email', '').strip()
        if email and re.match(self.email_pattern, email):
            validated['email'] = email.lower()

        # Validate phone
        phone = profile_data.get('phone', '').strip()
        if phone and re.search(self.phone_pattern, phone):
            validated['phone'] = phone

        # Validate profile URL
        profile_url = profile_data.get('profile_url', '').strip()
        if profile_url and re.match(self.linkedin_profile_pattern, profile_url):
            validated['profile_url'] = profile_url

        # Validate other fields
        for field in ['headline', 'location', 'company', 'about']:
            value = profile_data.get(field, '').strip()
            if value and len(value) > 2:
                validated[field] = value

        # Validate experience and education arrays
        for field in ['experience', 'education', 'skills']:
            value = profile_data.get(field, [])
            if isinstance(value, list) and value:
                validated[field] = value

        # Add metadata
        validated['scraped_at'] = time.strftime("%Y-%m-%d %H:%M:%S")
        validated['validation_score'] = self._calculate_validation_score(validated)

        return validated

    def _calculate_validation_score(self, profile_data: Dict[str, Any]) -> float:
        """Calculate a validation score for profile completeness"""
        score = 0.0
        max_score = 10.0

        # Essential fields
        if profile_data.get('name'): score += 2.0
        if profile_data.get('headline'): score += 1.5
        if profile_data.get('profile_url'): score += 1.0

        # Contact information
        if profile_data.get('email'): score += 2.0
        if profile_data.get('phone'): score += 1.5

        # Professional information
        if profile_data.get('company'): score += 1.0
        if profile_data.get('location'): score += 0.5
        if profile_data.get('experience'): score += 0.5

        return min(score / max_score, 1.0)
        
    async def initialize_driver(self, headless: bool = True):
        """Initialize Chrome driver with advanced anti-detection measures"""
        try:
            chrome_options = Options()

            if headless:
                chrome_options.add_argument("--headless=new")

            # Advanced anti-detection measures
            chrome_options.add_argument(f"--user-agent={self.user_agent.random}")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            chrome_options.add_argument("--disable-extensions")
            chrome_options.add_argument("--disable-plugins")
            chrome_options.add_argument("--disable-web-security")
            chrome_options.add_argument("--allow-running-insecure-content")
            chrome_options.add_argument("--disable-features=VizDisplayCompositor")

            # Randomize window size
            widths = [1366, 1920, 1440, 1536]
            heights = [768, 1080, 900, 864]
            width = random.choice(widths)
            height = random.choice(heights)
            chrome_options.add_argument(f"--window-size={width},{height}")

            # Add realistic preferences
            prefs = {
                "profile.default_content_setting_values": {
                    "notifications": 2,
                    "geolocation": 2,
                    "media_stream": 2,
                },
                "profile.managed_default_content_settings": {
                    "images": 2  # Don't load images for faster scraping
                }
            }
            chrome_options.add_experimental_option("prefs", prefs)

            self.driver = webdriver.Chrome(options=chrome_options)

            # Execute stealth scripts
            await self._setup_stealth_mode()

            self.wait = WebDriverWait(self.driver, 15)

            # Execute stealth scripts
            await self._setup_stealth_mode()

            # Initialize wait with custom timeout
            self.wait = WebDriverWait(self.driver, self.element_wait_timeout)

            # Validate driver is working
            await self._validate_driver()

            # Load existing session if available
            await self._load_session()

            logger.info("Chrome driver initialized successfully with anti-detection measures")
            self._reset_error_state()
            return True

        except Exception as e:
            logger.error(f"Failed to initialize driver: {e}")
            await self._handle_error(e, "driver_initialization")

            # Clean up failed driver
            if self.driver:
                try:
                    self.driver.quit()
                except:
                    pass
                self.driver = None

            raise

    async def _validate_driver(self):
        """Validate that the driver is working properly"""
        try:
            # Test basic navigation
            self.driver.get("about:blank")

            # Test JavaScript execution
            result = self.driver.execute_script("return 'test';")
            if result != 'test':
                raise Exception("JavaScript execution test failed")

            logger.info("Driver validation successful")

        except Exception as e:
            raise Exception(f"Driver validation failed: {e}")
    
    async def login(self, email: str, password: str) -> bool:
        """Login to LinkedIn with credentials and advanced detection handling"""
        try:
            # Validate inputs
            if not email or not password:
                raise ValueError("Email and password are required")

            if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
                raise ValueError("Invalid email format")

            # Check if already logged in
            if self.is_logged_in:
                logger.info("Already logged into LinkedIn")
                return True

            self.login_attempts += 1
            if self.login_attempts > self.max_login_attempts:
                logger.error("Maximum login attempts exceeded")
                return False

            logger.info(f"Attempting LinkedIn login (attempt {self.login_attempts}) for {email}")

            # Navigate to login page with random delay
            await self._smart_delay(2, 4)

            try:
                self.driver.get("https://www.linkedin.com/login")
                await self._smart_delay(3, 5)
            except Exception as e:
                raise Exception(f"Failed to navigate to LinkedIn login page: {e}")

            # Wait for login form
            email_field = self.wait.until(EC.presence_of_element_located((By.ID, "username")))
            password_field = self.driver.find_element(By.ID, "password")
            login_button = self.driver.find_element(By.CSS_SELECTOR, "button[type='submit']")

            # Clear fields first
            email_field.clear()
            password_field.clear()
            await asyncio.sleep(random.uniform(0.5, 1.5))

            # Human-like typing simulation
            await self._human_type(email_field, email)
            await asyncio.sleep(random.uniform(1, 2))
            await self._human_type(password_field, password)
            await asyncio.sleep(random.uniform(1, 2))

            # Random mouse movement before clicking
            actions = ActionChains(self.driver)
            actions.move_to_element(login_button).perform()
            await asyncio.sleep(random.uniform(0.5, 1))

            login_button.click()

            # Wait for login result with longer timeout
            await asyncio.sleep(random.uniform(3, 5))

            # Check for various login outcomes
            current_url = self.driver.current_url

            if "feed" in current_url or "mynetwork" in current_url:
                logger.info("LinkedIn login successful")
                self.is_logged_in = True
                await self._save_session()
                return True
            elif "challenge" in current_url or "captcha" in current_url:
                logger.warning("CAPTCHA or security challenge detected")
                await self._handle_security_challenge()
                return False
            elif "login-submit" in current_url or "login" in current_url:
                logger.error("Login failed - invalid credentials or account locked")
                return False
            else:
                # Check if we're actually logged in by looking for profile elements
                if await self._check_login_status():
                    logger.info("Login successful (detected via profile elements)")
                    self.is_logged_in = True
                    await self._save_session()
                    return True
                else:
                    logger.error("Login failed - unknown error")
                    return False

        except Exception as e:
            logger.error(f"Login error: {e}")
            return False

    async def _handle_security_challenge(self):
        """Handle LinkedIn security challenges"""
        try:
            logger.info("Handling LinkedIn security challenge")

            # Wait for manual intervention or automatic resolution
            max_wait = 300  # 5 minutes
            wait_time = 0

            while wait_time < max_wait:
                await asyncio.sleep(10)
                wait_time += 10

                if await self._check_login_status():
                    logger.info("Security challenge resolved successfully")
                    self.is_logged_in = True
                    await self._save_session()
                    return True

                logger.info(f"Waiting for security challenge resolution... ({wait_time}s)")

            logger.warning("Security challenge not resolved within timeout")
            return False

        except Exception as e:
            logger.error(f"Error handling security challenge: {e}")
            return False

    async def _setup_stealth_mode(self):
        """Setup advanced stealth mode to avoid detection"""
        try:
            # Remove webdriver property
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

            # Override the plugins property to use a custom getter
            self.driver.execute_script("""
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [1, 2, 3, 4, 5]
                });
            """)

            # Override the languages property to use a custom getter
            self.driver.execute_script("""
                Object.defineProperty(navigator, 'languages', {
                    get: () => ['en-US', 'en']
                });
            """)

            # Override the chrome property
            self.driver.execute_script("""
                window.chrome = {
                    runtime: {}
                };
            """)

            # Override permissions
            self.driver.execute_script("""
                const originalQuery = window.navigator.permissions.query;
                return window.navigator.permissions.query = (parameters) => (
                    parameters.name === 'notifications' ?
                        Promise.resolve({ state: Notification.permission }) :
                        originalQuery(parameters)
                );
            """)

            logger.info("Stealth mode configured successfully")

        except Exception as e:
            logger.warning(f"Failed to setup stealth mode: {e}")

    async def _load_session(self):
        """Load existing LinkedIn session if available"""
        try:
            if os.path.exists(self.session_file):
                with open(self.session_file, 'r') as f:
                    session_data = json.load(f)

                # Navigate to LinkedIn first
                self.driver.get("https://www.linkedin.com")
                await asyncio.sleep(2)

                # Add cookies
                for cookie in session_data.get('cookies', []):
                    try:
                        self.driver.add_cookie(cookie)
                    except Exception as e:
                        logger.warning(f"Failed to add cookie: {e}")

                # Refresh to apply cookies
                self.driver.refresh()
                await asyncio.sleep(3)

                # Check if still logged in
                if await self._check_login_status():
                    self.is_logged_in = True
                    logger.info("Successfully loaded existing LinkedIn session")
                else:
                    logger.info("Existing session expired, will need to login again")

        except Exception as e:
            logger.warning(f"Failed to load session: {e}")

    async def _save_session(self):
        """Save current LinkedIn session"""
        try:
            cookies = self.driver.get_cookies()
            session_data = {
                'cookies': cookies,
                'timestamp': time.time()
            }

            with open(self.session_file, 'w') as f:
                json.dump(session_data, f)

            logger.info("LinkedIn session saved successfully")

        except Exception as e:
            logger.warning(f"Failed to save session: {e}")

    async def _check_login_status(self) -> bool:
        """Check if currently logged into LinkedIn"""
        try:
            # Check for elements that indicate logged-in state
            login_indicators = [
                "nav-item__profile-member-photo",
                "global-nav__me",
                "feed-identity-module",
                "global-nav__primary-link--me"
            ]

            for indicator in login_indicators:
                try:
                    element = self.driver.find_element(By.CLASS_NAME, indicator)
                    if element:
                        return True
                except NoSuchElementException:
                    continue

            # Check URL patterns
            current_url = self.driver.current_url
            if "/feed/" in current_url or "/in/" in current_url:
                return True

            return False

        except Exception as e:
            logger.warning(f"Failed to check login status: {e}")
            return False

    async def search_profiles(self, search_query: str, max_results: int = 50, location: str = None, title: str = None) -> List[Dict[str, Any]]:
        """Search for LinkedIn profiles with advanced filters and robust error handling"""
        try:
            # Validate inputs
            if not search_query or not search_query.strip():
                raise ValueError("Search query cannot be empty")

            if max_results <= 0 or max_results > 1000:
                raise ValueError("Max results must be between 1 and 1000")

            if not self.is_logged_in:
                logger.error("Must be logged in to search profiles")
                return []

            # Check error cooldown
            if (self.last_error_time and
                time.time() - self.last_error_time < self.error_cooldown_period and
                self.consecutive_errors >= self.max_consecutive_errors):
                logger.warning("Still in error cooldown period, skipping search")
                return []

            logger.info(f"Searching LinkedIn profiles: '{search_query}' (max: {max_results})")

            # Build search URL with filters
            search_url = self._build_search_url(search_query, location, title)
            logger.info(f"Search URL: {search_url}")

            # Navigate with retry logic
            for attempt in range(self.max_retries):
                try:
                    self.driver.get(search_url)
                    await self._smart_delay(3, 5)

                    # Verify we're on the search results page
                    if not await self._verify_search_page():
                        raise Exception("Failed to reach search results page")

                    break
                except Exception as e:
                    if attempt == self.max_retries - 1:
                        raise Exception(f"Failed to navigate to search page after {self.max_retries} attempts: {e}")
                    logger.warning(f"Search navigation attempt {attempt + 1} failed: {e}")
                    await asyncio.sleep(self.retry_delay * (attempt + 1))

            profiles = []
            page = 1
            consecutive_empty_pages = 0
            start_time = time.time()

            while len(profiles) < max_results and page <= 20 and consecutive_empty_pages < 3:
                logger.info(f"Scraping page {page} (found {len(profiles)} profiles so far)")

                # Wait for search results to load
                await asyncio.sleep(random.uniform(2, 4))

                # Extract profiles from current page
                page_profiles = await self._extract_search_results()

                if not page_profiles:
                    consecutive_empty_pages += 1
                    logger.warning(f"No profiles found on page {page}")
                else:
                    consecutive_empty_pages = 0
                    profiles.extend(page_profiles)
                    logger.info(f"Extracted {len(page_profiles)} profiles from page {page}")

                # Check if we have enough profiles
                if len(profiles) >= max_results:
                    break

                # Try to go to next page
                if not await self._go_to_next_page():
                    logger.info("No more pages available")
                    break

                page += 1

                # Progressive delay to avoid rate limiting
                delay = random.uniform(3, 6) + (page * 0.5)
                await asyncio.sleep(delay)

                # Check rate limiting
                if self.profiles_scraped > self.max_profiles_per_session:
                    logger.warning("Reached maximum profiles per session, stopping")
                    break

            logger.info(f"Search completed: Found {len(profiles)} profiles across {page} pages")
            return profiles[:max_results]

        except Exception as e:
            logger.error(f"Profile search error: {e}")
            await self._handle_error(e, "profile_search")
            return []

    async def _verify_search_page(self) -> bool:
        """Verify we're on a valid LinkedIn search results page"""
        try:
            # Check for search results indicators
            search_indicators = [
                ".search-results-container",
                ".search-results",
                ".reusable-search__result-container",
                "[data-chameleon-result-urn]"
            ]

            for indicator in search_indicators:
                try:
                    element = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, indicator)))
                    if element:
                        logger.debug(f"Search page verified with indicator: {indicator}")
                        return True
                except TimeoutException:
                    continue

            # Check URL contains search
            current_url = self.driver.current_url
            if "/search/results/" in current_url:
                logger.debug("Search page verified by URL pattern")
                return True

            # Check for "no results" message
            no_results_selectors = [
                ".search-no-results",
                ".artdeco-empty-state",
                "[data-test-id='no-results']"
            ]

            for selector in no_results_selectors:
                try:
                    element = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if element and element.is_displayed():
                        logger.info("Search page shows no results")
                        return True
                except NoSuchElementException:
                    continue

            logger.warning("Could not verify search page")
            return False

        except Exception as e:
            logger.error(f"Error verifying search page: {e}")
            return False

    def _build_search_url(self, keywords: str, location: str = None, title: str = None) -> str:
        """Build LinkedIn search URL with proper filters"""
        base_url = "https://www.linkedin.com/search/results/people/"

        params = {
            "keywords": keywords,
            "origin": "GLOBAL_SEARCH_HEADER"
        }

        # Add location filter (for India)
        if location:
            if "india" in location.lower():
                params["geoUrn"] = '["103644278"]'  # LinkedIn's India geo URN
            else:
                params["keywords"] += f" {location}"

        # Add title filter (for CEO)
        if title:
            params["title"] = title

        # Build query string
        query_string = urlencode(params, quote_via=quote_plus)
        return f"{base_url}?{query_string}"

    async def search_ceos_in_india(self, max_results: int = 100) -> List[Dict[str, Any]]:
        """Specialized method to search for CEOs in India"""
        try:
            logger.info(f"Searching for CEOs in India (max: {max_results})")

            # Multiple search strategies for better coverage
            search_queries = [
                "CEO India",
                "Chief Executive Officer India",
                "Founder CEO India",
                "Managing Director India",
                "President CEO India"
            ]

            all_profiles = []
            seen_urls = set()

            for query in search_queries:
                if len(all_profiles) >= max_results:
                    break

                logger.info(f"Searching with query: {query}")

                profiles = await self.search_profiles(
                    search_query=query,
                    max_results=max_results // len(search_queries) + 10,
                    location="India",
                    title="CEO"
                )

                # Deduplicate profiles
                for profile in profiles:
                    profile_url = profile.get('profile_url', '')
                    if profile_url and profile_url not in seen_urls:
                        seen_urls.add(profile_url)
                        all_profiles.append(profile)

                # Delay between different searches
                await asyncio.sleep(random.uniform(5, 10))

            logger.info(f"Found {len(all_profiles)} unique CEO profiles in India")
            return all_profiles[:max_results]

        except Exception as e:
            logger.error(f"CEO search error: {e}")
            return []

    async def scrape_profile(self, profile_url: str) -> Dict[str, Any]:
        """Scrape detailed information from a LinkedIn profile"""
        try:
            logger.info(f"Scraping profile: {profile_url}")
            self.driver.get(profile_url)
            
            # Wait for profile to load
            await asyncio.sleep(3)
            
            profile_data = {
                "url": profile_url,
                "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "name": await self._extract_name(),
                "headline": await self._extract_headline(),
                "location": await self._extract_location(),
                "about": await self._extract_about(),
                "experience": await self._extract_experience(),
                "education": await self._extract_education(),
                "skills": await self._extract_skills(),
                "connections": await self._extract_connections(),
                "contact_info": await self._extract_contact_info(),
                "profile_image": await self._extract_profile_image()
            }
            
            logger.info(f"Successfully scraped profile: {profile_data.get('name', 'Unknown')}")
            return profile_data
            
        except Exception as e:
            logger.error(f"Profile scraping error: {e}")
            return {"url": profile_url, "error": str(e)}
    
    async def _extract_search_results(self) -> List[Dict[str, Any]]:
        """Extract comprehensive profile data from search results page with robust error handling"""
        profiles = []

        try:
            # Wait for results to load with timeout
            await self._smart_delay(2, 3)

            # Check if we're being rate limited or blocked
            if await self._check_for_rate_limiting():
                logger.warning("Rate limiting detected during profile extraction")
                return []

            # Try multiple selectors for profile cards (LinkedIn changes these frequently)
            card_selectors = [
                ".reusable-search__result-container",
                ".search-result__wrapper",
                ".entity-result",
                "[data-chameleon-result-urn]",
                ".search-result",
                ".artdeco-list__item"
            ]

            profile_cards = []
            for selector in card_selectors:
                try:
                    cards = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if cards and len(cards) > 0:
                        # Filter out non-profile cards
                        valid_cards = []
                        for card in cards:
                            if await self._is_valid_profile_card(card):
                                valid_cards.append(card)

                        if valid_cards:
                            profile_cards = valid_cards
                            logger.info(f"Found {len(valid_cards)} valid profile cards using selector: {selector}")
                            break
                except Exception as e:
                    logger.warning(f"Error with selector {selector}: {e}")
                    continue

            if not profile_cards:
                logger.warning("No valid profile cards found with any selector")
                return []

            for i, card in enumerate(profile_cards):
                try:
                    # Extract name with multiple selectors
                    name = await self._extract_name_from_card(card)
                    if not name:
                        continue

                    # Extract profile URL
                    profile_url = await self._extract_profile_url_from_card(card)
                    if not profile_url:
                        continue

                    # Clean profile URL (remove tracking parameters)
                    profile_url = self._clean_profile_url(profile_url)

                    # Extract headline/title
                    headline = await self._extract_headline_from_card(card)

                    # Extract location
                    location = await self._extract_location_from_card(card)

                    # Extract company information
                    company = await self._extract_company_from_card(card)

                    # Extract profile image
                    profile_image = await self._extract_profile_image_from_card(card)

                    # Extract mutual connections if available
                    mutual_connections = await self._extract_mutual_connections_from_card(card)

                    profile_data = {
                        "name": name,
                        "headline": headline,
                        "location": location,
                        "company": company,
                        "profile_url": profile_url,
                        "profile_image": profile_image,
                        "mutual_connections": mutual_connections,
                        "scraped_from": "search_results",
                        "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "search_position": i + 1
                    }

                    profiles.append(profile_data)
                    self.profiles_scraped += 1

                    logger.info(f"Extracted profile: {name} - {headline}")

                    # Small delay between extractions
                    await asyncio.sleep(random.uniform(0.1, 0.3))
                    
                except Exception as e:
                    logger.warning(f"Error extracting profile card: {e}")
                    continue
            
        except Exception as e:
            logger.error(f"Error extracting search results: {e}")
            await self._handle_error(e, "search_results_extraction")

        return profiles

    async def _check_for_rate_limiting(self) -> bool:
        """Check if we're being rate limited or blocked by LinkedIn"""
        try:
            # Check for rate limiting indicators
            rate_limit_indicators = [
                "too many requests",
                "rate limit",
                "temporarily blocked",
                "unusual activity",
                "security check",
                "verify you're human"
            ]

            page_text = self.driver.page_source.lower()
            for indicator in rate_limit_indicators:
                if indicator in page_text:
                    logger.warning(f"Rate limiting detected: {indicator}")
                    return True

            # Check for CAPTCHA
            captcha_selectors = [
                ".captcha",
                "[data-test-id='captcha']",
                ".challenge",
                ".security-challenge"
            ]

            for selector in captcha_selectors:
                try:
                    element = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if element and element.is_displayed():
                        logger.warning(f"CAPTCHA detected: {selector}")
                        return True
                except NoSuchElementException:
                    continue

            return False

        except Exception as e:
            logger.warning(f"Error checking for rate limiting: {e}")
            return False

    async def _is_valid_profile_card(self, card) -> bool:
        """Check if a card element represents a valid profile"""
        try:
            # Check for profile-specific elements
            profile_indicators = [
                "a[href*='/in/']",
                ".entity-result__title-text",
                ".actor-name",
                "[data-control-name='search_srp_result']"
            ]

            for indicator in profile_indicators:
                try:
                    element = card.find_element(By.CSS_SELECTOR, indicator)
                    if element:
                        return True
                except NoSuchElementException:
                    continue

            return False

        except Exception as e:
            logger.warning(f"Error validating profile card: {e}")
            return False

    async def _extract_name_from_card(self, card) -> str:
        """Extract name from profile card with multiple selectors"""
        name_selectors = [
            ".entity-result__title-text a span[aria-hidden='true']",
            ".actor-name",
            ".search-result__result-link",
            ".entity-result__title-text span",
            "a[data-control-name='search_srp_result'] span"
        ]

        for selector in name_selectors:
            try:
                element = card.find_element(By.CSS_SELECTOR, selector)
                name = element.text.strip()
                if name:
                    return name
            except NoSuchElementException:
                continue

        return ""

    async def _extract_profile_url_from_card(self, card) -> str:
        """Extract profile URL from card"""
        url_selectors = [
            ".entity-result__title-text a",
            ".search-result__result-link",
            "a[data-control-name='search_srp_result']",
            ".actor-name a"
        ]

        for selector in url_selectors:
            try:
                element = card.find_element(By.CSS_SELECTOR, selector)
                url = element.get_attribute("href")
                if url and "/in/" in url:
                    return url
            except NoSuchElementException:
                continue

        return ""

    async def _extract_headline_from_card(self, card) -> str:
        """Extract headline/title from card"""
        headline_selectors = [
            ".entity-result__primary-subtitle",
            ".search-result__snippets",
            ".actor-occupation",
            ".entity-result__summary"
        ]

        for selector in headline_selectors:
            try:
                element = card.find_element(By.CSS_SELECTOR, selector)
                headline = element.text.strip()
                if headline:
                    return headline
            except NoSuchElementException:
                continue

        return ""

    async def _extract_location_from_card(self, card) -> str:
        """Extract location from card"""
        location_selectors = [
            ".entity-result__secondary-subtitle",
            ".search-result__info .subline-level-2",
            ".actor-meta-item"
        ]

        for selector in location_selectors:
            try:
                element = card.find_element(By.CSS_SELECTOR, selector)
                location = element.text.strip()
                if location and not location.startswith("•"):
                    return location
            except NoSuchElementException:
                continue

        return ""

    async def _extract_company_from_card(self, card) -> str:
        """Extract company from headline or separate field"""
        try:
            # Try to extract company from headline
            headline = await self._extract_headline_from_card(card)
            if " at " in headline:
                company = headline.split(" at ")[-1].strip()
                return company
            elif " @ " in headline:
                company = headline.split(" @ ")[-1].strip()
                return company
        except:
            pass

        return ""

    async def _extract_profile_image_from_card(self, card) -> str:
        """Extract profile image URL from card"""
        image_selectors = [
            ".entity-result__image img",
            ".search-result__image img",
            ".actor-image img"
        ]

        for selector in image_selectors:
            try:
                element = card.find_element(By.CSS_SELECTOR, selector)
                image_url = element.get_attribute("src")
                if image_url:
                    return image_url
            except NoSuchElementException:
                continue

        return ""

    async def _extract_mutual_connections_from_card(self, card) -> str:
        """Extract mutual connections info from card"""
        try:
            mutual_element = card.find_element(By.CSS_SELECTOR, ".entity-result__insights")
            mutual_text = mutual_element.text.strip()
            return mutual_text
        except NoSuchElementException:
            return ""

    def _clean_profile_url(self, url: str) -> str:
        """Clean profile URL by removing tracking parameters"""
        if not url:
            return ""

        # Remove tracking parameters
        if "?" in url:
            url = url.split("?")[0]

        # Ensure it ends with /
        if not url.endswith("/"):
            url += "/"

        return url

    async def _extract_name(self) -> str:
        """Extract full name from profile with multiple selectors"""
        name_selectors = [
            "h1.text-heading-xlarge",
            ".pv-text-details__left-panel h1",
            ".ph5.pb5 h1",
            ".pv-top-card--list h1",
            "h1[data-anonymize='person-name']"
        ]

        for selector in name_selectors:
            try:
                name_element = self.driver.find_element(By.CSS_SELECTOR, selector)
                name = name_element.text.strip()
                if name:
                    return name
            except NoSuchElementException:
                continue

        return ""

    async def _extract_headline(self) -> str:
        """Extract professional headline with multiple selectors"""
        headline_selectors = [
            ".text-body-medium.break-words",
            ".pv-text-details__left-panel .text-body-medium",
            ".ph5.pb5 .text-body-medium",
            ".pv-top-card--list .text-body-medium",
            "[data-anonymize='headline']"
        ]

        for selector in headline_selectors:
            try:
                headline_element = self.driver.find_element(By.CSS_SELECTOR, selector)
                headline = headline_element.text.strip()
                if headline:
                    return headline
            except NoSuchElementException:
                continue

        return ""

    async def _extract_location(self) -> str:
        """Extract location information with multiple selectors"""
        location_selectors = [
            ".text-body-small.inline.t-black--light.break-words",
            ".pv-text-details__left-panel .text-body-small",
            ".ph5.pb5 .text-body-small",
            ".pv-top-card--list .text-body-small",
            "[data-anonymize='location']"
        ]

        for selector in location_selectors:
            try:
                location_element = self.driver.find_element(By.CSS_SELECTOR, selector)
                location = location_element.text.strip()
                if location and not location.startswith("Contact info"):
                    return location
            except NoSuchElementException:
                continue

        return ""
    
    async def _extract_about(self) -> str:
        """Extract about section with multiple selectors"""
        about_selectors = [
            "#about ~ .display-flex .inline-show-more-text",
            ".pv-about-section .pv-about__summary-text",
            ".about-section .pv-about__summary-text",
            ".pv-profile-section__card-item-v2 .pv-about__summary-text",
            "[data-section='summary'] .pv-about__summary-text",
            ".about .inline-show-more-text"
        ]

        for selector in about_selectors:
            try:
                about_element = self.driver.find_element(By.CSS_SELECTOR, selector)
                about_text = about_element.text.strip()
                if about_text:
                    return about_text
            except NoSuchElementException:
                continue

        return ""
    
    async def _extract_experience(self) -> List[Dict[str, str]]:
        """Extract comprehensive work experience"""
        experience = []

        # Multiple selectors for experience section
        exp_section_selectors = [
            "#experience",
            ".pv-profile-section.experience-section",
            "[data-section='experience']",
            ".experience .pv-profile-section__card-item-v2"
        ]

        exp_section = None
        for selector in exp_section_selectors:
            try:
                exp_section = self.driver.find_element(By.CSS_SELECTOR, selector)
                break
            except NoSuchElementException:
                continue

        if not exp_section:
            return experience

        try:
            # Multiple selectors for experience items
            exp_item_selectors = [
                ".artdeco-list__item",
                ".pv-entity__position-group-pager",
                ".pv-profile-section__card-item-v2",
                ".experience-item"
            ]

            exp_items = []
            for selector in exp_item_selectors:
                items = exp_section.find_elements(By.CSS_SELECTOR, selector)
                if items:
                    exp_items = items
                    break

            for i, item in enumerate(exp_items[:10]):  # Limit to 10 most recent
                try:
                    # Extract job title
                    title = await self._extract_job_title_from_item(item)

                    # Extract company name
                    company = await self._extract_company_from_item(item)

                    # Extract duration
                    duration = await self._extract_duration_from_item(item)

                    # Extract location
                    location = await self._extract_job_location_from_item(item)

                    # Extract description if available
                    description = await self._extract_job_description_from_item(item)

                    if title or company:  # At least one should be present
                        experience.append({
                            "title": title,
                            "company": company,
                            "duration": duration,
                            "location": location,
                            "description": description,
                            "position": i + 1
                        })

                except Exception as e:
                    logger.warning(f"Error extracting experience item {i}: {e}")
                    continue

        except Exception as e:
            logger.warning(f"Error extracting experience section: {e}")
        
        return experience

    async def _extract_job_title_from_item(self, item) -> str:
        """Extract job title from experience item"""
        title_selectors = [
            ".mr1.t-bold span[aria-hidden='true']",
            ".pv-entity__summary-info h3",
            ".experience-item__title",
            ".t-16.t-black.t-bold",
            "h3 span[aria-hidden='true']"
        ]

        for selector in title_selectors:
            try:
                element = item.find_element(By.CSS_SELECTOR, selector)
                title = element.text.strip()
                if title:
                    return title
            except NoSuchElementException:
                continue

        return ""

    async def _extract_company_from_item(self, item) -> str:
        """Extract company name from experience item"""
        company_selectors = [
            ".t-14.t-normal span[aria-hidden='true']",
            ".pv-entity__secondary-title",
            ".experience-item__company",
            ".t-14.t-black--light span",
            "h4 span[aria-hidden='true']"
        ]

        for selector in company_selectors:
            try:
                element = item.find_element(By.CSS_SELECTOR, selector)
                company = element.text.strip()
                if company and not company.startswith("·"):
                    return company
            except NoSuchElementException:
                continue

        return ""

    async def _extract_duration_from_item(self, item) -> str:
        """Extract duration from experience item"""
        duration_selectors = [
            ".t-14.t-normal.t-black--light span[aria-hidden='true']",
            ".pv-entity__bullet-item-v2",
            ".experience-item__duration",
            ".t-12.t-black--light span"
        ]

        for selector in duration_selectors:
            try:
                element = item.find_element(By.CSS_SELECTOR, selector)
                duration = element.text.strip()
                if duration and ("year" in duration.lower() or "month" in duration.lower() or "present" in duration.lower()):
                    return duration
            except NoSuchElementException:
                continue

        return ""

    async def _extract_job_location_from_item(self, item) -> str:
        """Extract job location from experience item"""
        location_selectors = [
            ".pv-entity__location span",
            ".experience-item__location",
            ".t-12.t-black--light.pb1 span"
        ]

        for selector in location_selectors:
            try:
                element = item.find_element(By.CSS_SELECTOR, selector)
                location = element.text.strip()
                if location:
                    return location
            except NoSuchElementException:
                continue

        return ""

    async def _extract_job_description_from_item(self, item) -> str:
        """Extract job description from experience item"""
        description_selectors = [
            ".pv-entity__description",
            ".experience-item__description",
            ".inline-show-more-text"
        ]

        for selector in description_selectors:
            try:
                element = item.find_element(By.CSS_SELECTOR, selector)
                description = element.text.strip()
                if description and len(description) > 10:  # Meaningful description
                    return description[:500]  # Limit length
            except NoSuchElementException:
                continue

        return ""

    async def _extract_education(self) -> List[Dict[str, str]]:
        """Extract education information"""
        education = []
        try:
            edu_section = self.driver.find_element(By.ID, "education")
            edu_items = edu_section.find_elements(By.CSS_SELECTOR, ".artdeco-list__item")
            
            for item in edu_items[:3]:  # Limit to 3 most recent
                try:
                    school = item.find_element(By.CSS_SELECTOR, ".mr1.t-bold span[aria-hidden='true']").text
                    degree = item.find_element(By.CSS_SELECTOR, ".t-14.t-normal span[aria-hidden='true']").text
                    
                    education.append({
                        "school": school,
                        "degree": degree
                    })
                except NoSuchElementException:
                    continue
                    
        except NoSuchElementException:
            pass
        
        return education
    
    async def _extract_skills(self) -> List[str]:
        """Extract skills"""
        skills = []
        try:
            skills_section = self.driver.find_element(By.ID, "skills")
            skill_items = skills_section.find_elements(By.CSS_SELECTOR, ".mr1.t-bold span[aria-hidden='true']")
            
            for item in skill_items[:10]:  # Limit to 10 skills
                skills.append(item.text.strip())
                
        except NoSuchElementException:
            pass
        
        return skills
    
    async def _extract_connections(self) -> str:
        """Extract connection count"""
        try:
            conn_element = self.driver.find_element(By.CSS_SELECTOR, ".t-black--light.t-normal")
            return conn_element.text.strip()
        except NoSuchElementException:
            return ""
    
    async def _extract_contact_info(self) -> Dict[str, str]:
        """Extract contact information by clicking contact info button"""
        contact = {}

        try:
            # Try to find and click contact info button
            contact_button_selectors = [
                "a[data-control-name='contact_see_more']",
                ".pv-s-profile-actions__contact",
                "button[aria-label*='contact']",
                ".contact-see-more-less"
            ]

            contact_button = None
            for selector in contact_button_selectors:
                try:
                    contact_button = self.driver.find_element(By.CSS_SELECTOR, selector)
                    break
                except NoSuchElementException:
                    continue

            if contact_button:
                # Scroll to button and click
                self.driver.execute_script("arguments[0].scrollIntoView(true);", contact_button)
                await asyncio.sleep(1)
                contact_button.click()
                await asyncio.sleep(2)

                # Extract contact information from modal
                contact = await self._extract_contact_from_modal()

                # Close modal
                try:
                    close_button = self.driver.find_element(By.CSS_SELECTOR, "button[aria-label='Dismiss']")
                    close_button.click()
                    await asyncio.sleep(1)
                except NoSuchElementException:
                    pass

            # Also try to extract any visible contact info from profile
            visible_contact = await self._extract_visible_contact_info()
            contact.update(visible_contact)

        except Exception as e:
            logger.warning(f"Error extracting contact info: {e}")

        return contact

    async def _extract_contact_from_modal(self) -> Dict[str, str]:
        """Extract contact info from contact modal"""
        contact = {}

        try:
            # Wait for modal to load
            await asyncio.sleep(2)

            # Extract email
            email_selectors = [
                ".ci-email .pv-contact-info__contact-link",
                "a[href^='mailto:']",
                ".contact-info-email"
            ]

            for selector in email_selectors:
                try:
                    email_element = self.driver.find_element(By.CSS_SELECTOR, selector)
                    email = email_element.text.strip() or email_element.get_attribute("href").replace("mailto:", "")
                    if email and "@" in email:
                        contact["email"] = email
                        break
                except NoSuchElementException:
                    continue

            # Extract phone
            phone_selectors = [
                ".ci-phone .pv-contact-info__contact-link",
                "a[href^='tel:']",
                ".contact-info-phone"
            ]

            for selector in phone_selectors:
                try:
                    phone_element = self.driver.find_element(By.CSS_SELECTOR, selector)
                    phone = phone_element.text.strip() or phone_element.get_attribute("href").replace("tel:", "")
                    if phone:
                        contact["phone"] = phone
                        break
                except NoSuchElementException:
                    continue

            # Extract website
            website_selectors = [
                ".ci-websites .pv-contact-info__contact-link",
                "a[href^='http']",
                ".contact-info-website"
            ]

            for selector in website_selectors:
                try:
                    website_element = self.driver.find_element(By.CSS_SELECTOR, selector)
                    website = website_element.get_attribute("href")
                    if website and website.startswith("http"):
                        contact["website"] = website
                        break
                except NoSuchElementException:
                    continue

        except Exception as e:
            logger.warning(f"Error extracting from contact modal: {e}")

        return contact

    async def _extract_visible_contact_info(self) -> Dict[str, str]:
        """Extract any visible contact info from profile page"""
        contact = {}

        try:
            # Look for any visible email addresses
            page_text = self.driver.page_source
            import re

            # Extract emails using regex
            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            emails = re.findall(email_pattern, page_text)
            if emails:
                contact["email"] = emails[0]  # Take first found email

            # Extract phone numbers using regex
            phone_pattern = r'(\+\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
            phones = re.findall(phone_pattern, page_text)
            if phones:
                contact["phone"] = phones[0]  # Take first found phone

        except Exception as e:
            logger.warning(f"Error extracting visible contact info: {e}")

        return contact
    
    async def _extract_profile_image(self) -> str:
        """Extract profile image URL"""
        try:
            img_element = self.driver.find_element(By.CSS_SELECTOR, ".pv-top-card-profile-picture__image")
            return img_element.get_attribute("src")
        except NoSuchElementException:
            return ""
    
    async def _go_to_next_page(self) -> bool:
        """Navigate to next page of search results"""
        try:
            next_button = self.driver.find_element(By.CSS_SELECTOR, "button[aria-label='Next']")
            if next_button.is_enabled():
                next_button.click()
                await asyncio.sleep(3)
                return True
        except NoSuchElementException:
            pass
        
        return False
    
    async def _human_type(self, element, text: str):
        """Simulate human-like typing"""
        for char in text:
            element.send_keys(char)
            await asyncio.sleep(0.05 + (0.1 * asyncio.get_event_loop().time() % 0.1))
    
    async def close(self):
        """Close the driver"""
        if self.driver:
            self.driver.quit()
            logger.info("LinkedIn scraper driver closed")
    
    def __del__(self):
        """Cleanup on destruction"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
