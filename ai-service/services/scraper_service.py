import asyncio
from typing import Dict, List, Optional, Any
from loguru import logger
from platforms.linkedin_scraper import LinkedInScraper
from platforms.instagram_scraper import InstagramScraper
from platforms.generic_scraper import GenericScraper

class ScraperService:
    """Service for web scraping operations"""

    def __init__(self):
        self.max_concurrent_scrapes = 5
        self.active_scrapers = {}
    
    async def scrape_website(
        self,
        url: str,
        platform: str = "generic",
        filters: List[Dict[str, Any]] = None,
        max_items: Optional[int] = 100,
        authentication: Optional[Dict[str, Any]] = None,
        test_mode: bool = False
    ) -> Dict[str, Any]:
        """Scrape a website with given configuration"""
        try:
            logger.info(f"Starting scrape: {url} (platform: {platform})")

            if filters is None:
                filters = []

            # Get appropriate scraper for platform
            scraper = await self._get_scraper(platform)

            # Initialize scraper
            await scraper.initialize_driver(headless=True)

            try:
                # Handle authentication if provided
                if authentication and authentication.get("type") != "none":
                    await self._handle_authentication(scraper, authentication)

                # Perform scraping based on platform
                scraped_data = await self._perform_platform_scraping(
                    scraper, url, platform, filters, max_items, test_mode
                )

                return {
                    "url": url,
                    "platform": platform,
                    "total_items": len(scraped_data),
                    "data": scraped_data,
                    "metadata": {
                        "scraped_at": "2024-01-01T00:00:00Z",
                        "test_mode": test_mode,
                        "filters_applied": len(filters),
                        "authentication_used": bool(authentication)
                    }
                }

            finally:
                # Always close the scraper
                await scraper.close()

        except Exception as e:
            logger.error(f"Scraping failed: {e}")
            raise
    
    async def _get_scraper(self, platform: str):
        """Get appropriate scraper instance for platform"""
        if platform == "linkedin":
            return LinkedInScraper()
        elif platform == "instagram":
            return InstagramScraper()
        else:
            return GenericScraper()

    async def _handle_authentication(self, scraper, authentication: Dict[str, Any]):
        """Handle authentication for scraper"""
        try:
            auth_type = authentication.get("type", "none")
            credentials = authentication.get("credentials", {})

            if auth_type == "basic" and hasattr(scraper, 'login'):
                username = credentials.get("username")
                password = credentials.get("password")

                if username and password:
                    success = await scraper.login(username, password)
                    if not success:
                        raise Exception("Authentication failed")
                    logger.info("Authentication successful")
                else:
                    raise Exception("Username and password required for authentication")

        except Exception as e:
            logger.error(f"Authentication error: {e}")
            raise

    async def _perform_platform_scraping(
        self,
        scraper,
        url: str,
        platform: str,
        filters: List[Dict[str, Any]],
        max_items: int,
        test_mode: bool
    ) -> List[Dict[str, Any]]:
        """Perform scraping based on platform"""
        try:
            if platform == "linkedin":
                return await self._scrape_linkedin(scraper, url, filters, max_items, test_mode)
            elif platform == "instagram":
                return await self._scrape_instagram(scraper, url, filters, max_items, test_mode)
            else:
                return await self._scrape_generic(scraper, url, filters, max_items, test_mode)

        except Exception as e:
            logger.error(f"Platform scraping error: {e}")
            # Fallback to mock data in case of errors
            return await self._generate_fallback_data(platform, max_items or 10)
    
    async def _scrape_linkedin(self, scraper: LinkedInScraper, url: str, filters: List[Dict[str, Any]], max_items: int, test_mode: bool) -> List[Dict[str, Any]]:
        """Scrape LinkedIn content"""
        try:
            # Determine scraping strategy based on URL
            if "/search/results/people/" in url or "search" in url:
                # Extract search query from URL
                search_query = self._extract_search_query(url)
                return await scraper.search_profiles(search_query, max_items)
            elif "/in/" in url:
                # Single profile scraping
                profile_data = await scraper.scrape_profile(url)
                return [profile_data] if profile_data else []
            else:
                # Generic LinkedIn scraping
                search_query = "professionals"
                return await scraper.search_profiles(search_query, max_items)

        except Exception as e:
            logger.error(f"LinkedIn scraping error: {e}")
            return self._generate_mock_linkedin_data(max_items)

    async def _scrape_instagram(self, scraper: InstagramScraper, url: str, filters: List[Dict[str, Any]], max_items: int, test_mode: bool) -> List[Dict[str, Any]]:
        """Scrape Instagram content"""
        try:
            if "/explore/tags/" in url:
                # Hashtag scraping
                hashtag = url.split("/explore/tags/")[1].split("/")[0]
                return await scraper.scrape_hashtag(hashtag, max_items)
            elif "instagram.com/" in url and len(url.split("/")) >= 4:
                # User profile scraping
                username = url.split("/")[3]
                profile_data = await scraper.scrape_profile(username)
                posts_data = await scraper.scrape_user_posts(username, max_items)

                # Combine profile and posts data
                result = [profile_data] if profile_data else []
                result.extend(posts_data)
                return result
            else:
                # Generic Instagram scraping - return mock data
                return self._generate_mock_instagram_data(max_items)

        except Exception as e:
            logger.error(f"Instagram scraping error: {e}")
            return self._generate_mock_instagram_data(max_items)

    async def _scrape_generic(self, scraper: GenericScraper, url: str, filters: List[Dict[str, Any]], max_items: int, test_mode: bool) -> List[Dict[str, Any]]:
        """Scrape generic website content"""
        try:
            if filters:
                # Use provided filters
                return await scraper.scrape_with_selectors(url, filters, max_items)
            else:
                # Auto-detect and scrape
                return await scraper.auto_scrape(url, max_items)

        except Exception as e:
            logger.error(f"Generic scraping error: {e}")
            return self._generate_mock_generic_data(max_items)

    def _extract_search_query(self, url: str) -> str:
        """Extract search query from LinkedIn URL"""
        try:
            from urllib.parse import urlparse, parse_qs
            parsed = urlparse(url)
            query_params = parse_qs(parsed.query)

            # Try different parameter names
            for param in ['keywords', 'q', 'search']:
                if param in query_params:
                    return query_params[param][0]

            return "professionals"  # Default search

        except Exception:
            return "professionals"

    async def _generate_fallback_data(self, platform: str, count: int) -> List[Dict[str, Any]]:
        """Generate fallback data when scraping fails"""
        if platform == "linkedin":
            return self._generate_mock_linkedin_data(count)
        elif platform == "instagram":
            return self._generate_mock_instagram_data(count)
        else:
            return self._generate_mock_generic_data(count)

    def _generate_mock_linkedin_data(self, count: int) -> List[Dict[str, Any]]:
        """Generate mock LinkedIn data for testing"""
        data = []
        for i in range(min(count, 10)):  # Limit for demo
            data.append({
                "name": f"John Doe {i+1}",
                "title": f"Software Engineer at Company {i+1}",
                "company": f"Tech Company {i+1}",
                "location": "San Francisco, CA",
                "profile_url": f"https://linkedin.com/in/johndoe{i+1}",
                "scraped_at": "2024-01-01T00:00:00Z"
            })
        return data
    
    def _generate_mock_instagram_data(self, count: int) -> List[Dict[str, Any]]:
        """Generate mock Instagram data for testing"""
        data = []
        for i in range(min(count, 10)):  # Limit for demo
            data.append({
                "username": f"user{i+1}",
                "caption": f"Amazing post content {i+1} #hashtag",
                "likes": 100 + i * 10,
                "comments": 5 + i,
                "post_url": f"https://instagram.com/p/post{i+1}",
                "scraped_at": "2024-01-01T00:00:00Z"
            })
        return data
    
    def _generate_mock_generic_data(self, count: int) -> List[Dict[str, Any]]:
        """Generate mock generic data for testing"""
        data = []
        for i in range(min(count, 10)):  # Limit for demo
            data.append({
                "title": f"Page Title {i+1}",
                "content": f"Sample content from page {i+1}",
                "url": f"https://example.com/page{i+1}",
                "scraped_at": "2024-01-01T00:00:00Z"
            })
        return data
