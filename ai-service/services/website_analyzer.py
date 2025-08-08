import asyncio
from typing import Dict, List, Optional, Any
from urllib.parse import urlparse
import re
from loguru import logger
from platforms.generic_scraper import GenericScraper

class WebsiteAnalyzer:
    """Service for analyzing websites and detecting their structure"""
    
    def __init__(self):
        self.platform_patterns = {
            "linkedin": [
                r"linkedin\.com",
                r"li\.com"
            ],
            "instagram": [
                r"instagram\.com",
                r"instagr\.am"
            ],
            "twitter": [
                r"twitter\.com",
                r"t\.co"
            ],
            "facebook": [
                r"facebook\.com",
                r"fb\.com"
            ]
        }
    
    async def analyze_website(
        self, 
        url: str, 
        platform: str = "generic", 
        deep_analysis: bool = False
    ) -> Dict[str, Any]:
        """Analyze a website and return its structure"""
        try:
            logger.info(f"Analyzing website: {url}")
            
            # Basic URL analysis
            parsed_url = urlparse(url)
            domain = parsed_url.netloc
            
            # Detect platform if not specified
            if platform == "generic":
                platform = await self.detect_platform(url)
            
            analysis_result = {
                "url": url,
                "domain": domain,
                "platform": platform,
                "structure": await self._analyze_structure(url, platform),
                "suggested_filters": await self.suggest_filters(url, platform),
                "metadata": {
                    "analyzed_at": "2024-01-01T00:00:00Z",
                    "deep_analysis": deep_analysis
                }
            }
            
            if deep_analysis:
                analysis_result["deep_analysis"] = await self._perform_deep_analysis(url)
            
            return analysis_result
            
        except Exception as e:
            logger.error(f"Website analysis failed: {e}")
            raise
    
    async def detect_platform(self, url: str) -> str:
        """Detect the platform type based on URL"""
        try:
            for platform, patterns in self.platform_patterns.items():
                for pattern in patterns:
                    if re.search(pattern, url, re.IGNORECASE):
                        return platform
            
            return "generic"
            
        except Exception as e:
            logger.error(f"Platform detection failed: {e}")
            return "generic"
    
    async def suggest_filters(self, url: str, platform: str = "generic") -> List[Dict[str, Any]]:
        """Suggest scraping filters based on platform and URL analysis"""
        try:
            if platform == "linkedin":
                return self._get_linkedin_filters()
            elif platform == "instagram":
                return self._get_instagram_filters()
            else:
                return self._get_generic_filters()
                
        except Exception as e:
            logger.error(f"Filter suggestion failed: {e}")
            return []
    
    async def _analyze_structure(self, url: str, platform: str) -> Dict[str, Any]:
        """Analyze the structure of the website"""
        try:
            if platform == "generic":
                # Use generic scraper for detailed analysis
                scraper = GenericScraper()
                analysis = await scraper.analyze_website(url)
                await scraper.close()

                return {
                    "page_type": analysis.get("content_types", ["unknown"])[0] if analysis.get("content_types") else "unknown",
                    "has_pagination": analysis.get("pagination", {}).get("has_pagination", False),
                    "estimated_items": analysis.get("estimated_items", 0),
                    "load_type": analysis.get("load_type", "static"),
                    "structure_details": analysis.get("structure_analysis", {})
                }
            else:
                # Platform-specific analysis
                return {
                    "page_type": "search_results" if "search" in url else "profile",
                    "has_pagination": True,
                    "estimated_items": 100,
                    "load_type": "dynamic" if platform in ["linkedin", "instagram"] else "static"
                }
        except Exception as e:
            logger.error(f"Structure analysis error: {e}")
            return {
                "page_type": "unknown",
                "has_pagination": False,
                "estimated_items": 0,
                "load_type": "static"
            }
    
    async def _perform_deep_analysis(self, url: str) -> Dict[str, Any]:
        """Perform deep analysis of the website"""
        # TODO: Implement deep analysis with AI models
        return {
            "content_type": "professional_profiles",
            "data_quality": "high",
            "extraction_complexity": "medium"
        }
    
    def _get_linkedin_filters(self) -> List[Dict[str, Any]]:
        """Get default LinkedIn filters"""
        return [
            {
                "id": "name",
                "name": "Full Name",
                "selector": ".entity-result__title-text a span[aria-hidden='true']",
                "type": "text",
                "required": True
            },
            {
                "id": "title",
                "name": "Job Title",
                "selector": ".entity-result__primary-subtitle",
                "type": "text",
                "required": False
            },
            {
                "id": "company",
                "name": "Company",
                "selector": ".entity-result__secondary-subtitle",
                "type": "text",
                "required": False
            },
            {
                "id": "location",
                "name": "Location",
                "selector": ".entity-result__summary .t-12",
                "type": "text",
                "required": False
            },
            {
                "id": "profile_url",
                "name": "Profile URL",
                "selector": ".entity-result__title-text a",
                "type": "link",
                "required": True
            }
        ]
    
    def _get_instagram_filters(self) -> List[Dict[str, Any]]:
        """Get default Instagram filters"""
        return [
            {
                "id": "username",
                "name": "Username",
                "selector": "a[href*='/']",
                "type": "text",
                "required": True
            },
            {
                "id": "caption",
                "name": "Caption",
                "selector": "article div[data-testid='post-caption']",
                "type": "text",
                "required": False
            },
            {
                "id": "likes",
                "name": "Likes Count",
                "selector": "button span",
                "type": "number",
                "required": False
            }
        ]
    
    def _get_generic_filters(self) -> List[Dict[str, Any]]:
        """Get default generic filters"""
        return [
            {
                "id": "title",
                "name": "Page Title",
                "selector": "title",
                "type": "text",
                "required": False
            },
            {
                "id": "links",
                "name": "All Links",
                "selector": "a[href]",
                "type": "link",
                "required": False
            },
            {
                "id": "text_content",
                "name": "Text Content",
                "selector": "p, div, span",
                "type": "text",
                "required": False
            }
        ]
