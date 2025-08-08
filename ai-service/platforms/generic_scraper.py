import asyncio
import json
import time
from typing import Dict, List, Optional, Any, Union
from urllib.parse import urlparse, urljoin
from loguru import logger
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from bs4 import BeautifulSoup
import requests
from fake_useragent import UserAgent

class GenericScraper:
    """Universal web scraper with AI-powered adaptation"""
    
    def __init__(self):
        self.driver = None
        self.wait = None
        self.user_agent = UserAgent()
        self.session = requests.Session()
        
    async def initialize_driver(self, headless: bool = True):
        """Initialize Chrome driver"""
        try:
            chrome_options = Options()
            
            if headless:
                chrome_options.add_argument("--headless")
            
            # Standard options
            chrome_options.add_argument(f"--user-agent={self.user_agent.random}")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            chrome_options.add_argument("--window-size=1920,1080")
            
            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            self.wait = WebDriverWait(self.driver, 15)
            logger.info("Generic scraper driver initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize driver: {e}")
            raise
    
    async def analyze_website(self, url: str) -> Dict[str, Any]:
        """Analyze website structure and suggest scraping strategies"""
        try:
            logger.info(f"Analyzing website: {url}")
            
            # First, try with requests for faster analysis
            response = self.session.get(url, headers={'User-Agent': self.user_agent.random})
            soup = BeautifulSoup(response.content, 'html.parser')
            
            analysis = {
                "url": url,
                "title": soup.title.string if soup.title else "",
                "meta_description": self._extract_meta_description(soup),
                "structure_analysis": await self._analyze_structure(soup),
                "content_types": await self._detect_content_types(soup),
                "pagination": await self._detect_pagination(soup),
                "forms": await self._detect_forms(soup),
                "suggested_selectors": await self._suggest_selectors(soup),
                "load_type": await self._detect_load_type(url),
                "estimated_items": await self._estimate_item_count(soup),
                "robots_txt": await self._check_robots_txt(url),
                "rate_limit_info": await self._detect_rate_limits(response)
            }
            
            logger.info(f"Website analysis complete for: {url}")
            return analysis
            
        except Exception as e:
            logger.error(f"Website analysis error: {e}")
            return {"url": url, "error": str(e)}
    
    async def scrape_with_selectors(self, url: str, selectors: List[Dict[str, Any]], max_items: int = 100) -> List[Dict[str, Any]]:
        """Scrape website using provided CSS selectors"""
        try:
            logger.info(f"Scraping {url} with custom selectors")
            
            # Determine if we need JavaScript rendering
            load_type = await self._detect_load_type(url)
            
            if load_type == "dynamic":
                return await self._scrape_dynamic_content(url, selectors, max_items)
            else:
                return await self._scrape_static_content(url, selectors, max_items)
                
        except Exception as e:
            logger.error(f"Scraping error: {e}")
            return []
    
    async def auto_scrape(self, url: str, max_items: int = 100) -> List[Dict[str, Any]]:
        """Automatically detect and scrape content from website"""
        try:
            logger.info(f"Auto-scraping: {url}")
            
            # First analyze the website
            analysis = await self.analyze_website(url)
            
            # Use suggested selectors
            suggested_selectors = analysis.get("suggested_selectors", [])
            
            if suggested_selectors:
                return await self.scrape_with_selectors(url, suggested_selectors, max_items)
            else:
                # Fallback to basic content extraction
                return await self._extract_basic_content(url, max_items)
                
        except Exception as e:
            logger.error(f"Auto-scraping error: {e}")
            return []
    
    async def _scrape_dynamic_content(self, url: str, selectors: List[Dict[str, Any]], max_items: int) -> List[Dict[str, Any]]:
        """Scrape content that requires JavaScript rendering"""
        try:
            self.driver.get(url)
            await asyncio.sleep(3)
            
            # Handle infinite scroll if detected
            if await self._has_infinite_scroll():
                await self._handle_infinite_scroll(max_items)
            
            # Extract data using selectors
            items = []
            
            # Find container elements
            container_selector = await self._find_container_selector()
            if container_selector:
                containers = self.driver.find_elements(By.CSS_SELECTOR, container_selector)
                
                for container in containers[:max_items]:
                    item_data = {}
                    
                    for selector_config in selectors:
                        field_name = selector_config.get("name", "field")
                        css_selector = selector_config.get("selector", "")
                        field_type = selector_config.get("type", "text")
                        
                        try:
                            value = await self._extract_field_value(container, css_selector, field_type)
                            item_data[field_name] = value
                        except Exception as e:
                            logger.warning(f"Error extracting {field_name}: {e}")
                            item_data[field_name] = ""
                    
                    if item_data:
                        item_data["scraped_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
                        items.append(item_data)
            
            return items
            
        except Exception as e:
            logger.error(f"Dynamic scraping error: {e}")
            return []
    
    async def _scrape_static_content(self, url: str, selectors: List[Dict[str, Any]], max_items: int) -> List[Dict[str, Any]]:
        """Scrape static content using requests and BeautifulSoup"""
        try:
            response = self.session.get(url, headers={'User-Agent': self.user_agent.random})
            soup = BeautifulSoup(response.content, 'html.parser')
            
            items = []
            
            # Find container elements
            container_selector = await self._find_container_selector_bs4(soup)
            if container_selector:
                containers = soup.select(container_selector)
                
                for container in containers[:max_items]:
                    item_data = {}
                    
                    for selector_config in selectors:
                        field_name = selector_config.get("name", "field")
                        css_selector = selector_config.get("selector", "")
                        field_type = selector_config.get("type", "text")
                        
                        try:
                            value = await self._extract_field_value_bs4(container, css_selector, field_type)
                            item_data[field_name] = value
                        except Exception as e:
                            logger.warning(f"Error extracting {field_name}: {e}")
                            item_data[field_name] = ""
                    
                    if item_data:
                        item_data["scraped_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
                        items.append(item_data)
            
            return items
            
        except Exception as e:
            logger.error(f"Static scraping error: {e}")
            return []
    
    async def _extract_basic_content(self, url: str, max_items: int) -> List[Dict[str, Any]]:
        """Extract basic content when no specific selectors are provided"""
        try:
            response = self.session.get(url, headers={'User-Agent': self.user_agent.random})
            soup = BeautifulSoup(response.content, 'html.parser')
            
            items = []
            
            # Extract common content types
            articles = soup.find_all(['article', 'div'], class_=lambda x: x and any(
                keyword in x.lower() for keyword in ['post', 'item', 'card', 'entry', 'product']
            ))
            
            for article in articles[:max_items]:
                item_data = {
                    "title": self._extract_title(article),
                    "content": self._extract_content(article),
                    "links": self._extract_links(article),
                    "images": self._extract_images(article),
                    "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S")
                }
                
                if any(item_data.values()):  # Only add if we found some content
                    items.append(item_data)
            
            return items
            
        except Exception as e:
            logger.error(f"Basic content extraction error: {e}")
            return []
    
    def _extract_meta_description(self, soup: BeautifulSoup) -> str:
        """Extract meta description"""
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        return meta_desc.get('content', '') if meta_desc else ''
    
    async def _analyze_structure(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Analyze HTML structure"""
        return {
            "has_nav": bool(soup.find('nav')),
            "has_header": bool(soup.find('header')),
            "has_footer": bool(soup.find('footer')),
            "has_sidebar": bool(soup.find(['aside', 'div'], class_=lambda x: x and 'sidebar' in x.lower())),
            "main_content_area": bool(soup.find(['main', 'div'], id=lambda x: x and 'content' in x.lower())),
            "total_links": len(soup.find_all('a')),
            "total_images": len(soup.find_all('img')),
            "total_forms": len(soup.find_all('form'))
        }
    
    async def _detect_content_types(self, soup: BeautifulSoup) -> List[str]:
        """Detect types of content on the page"""
        content_types = []
        
        if soup.find_all(['article', 'div'], class_=lambda x: x and 'post' in x.lower()):
            content_types.append('blog_posts')
        
        if soup.find_all(['div', 'li'], class_=lambda x: x and 'product' in x.lower()):
            content_types.append('products')
        
        if soup.find_all(['div', 'article'], class_=lambda x: x and 'news' in x.lower()):
            content_types.append('news')
        
        if soup.find_all('table'):
            content_types.append('tables')
        
        if soup.find_all(['div', 'section'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['profile', 'user', 'member']
        )):
            content_types.append('profiles')
        
        return content_types
    
    async def _detect_pagination(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Detect pagination elements"""
        pagination_info = {
            "has_pagination": False,
            "type": "none",
            "selectors": []
        }
        
        # Look for common pagination patterns
        pagination_elements = soup.find_all(['nav', 'div', 'ul'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['pagination', 'pager', 'page-nav']
        ))
        
        if pagination_elements:
            pagination_info["has_pagination"] = True
            pagination_info["type"] = "numbered"
            pagination_info["selectors"] = [elem.get('class', []) for elem in pagination_elements]
        
        # Check for "Load More" buttons
        load_more = soup.find_all(['button', 'a'], string=lambda x: x and any(
            keyword in x.lower() for keyword in ['load more', 'show more', 'next']
        ))
        
        if load_more:
            pagination_info["has_pagination"] = True
            pagination_info["type"] = "load_more"
        
        return pagination_info
    
    async def _detect_forms(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Detect forms on the page"""
        forms = []
        
        for form in soup.find_all('form'):
            form_info = {
                "action": form.get('action', ''),
                "method": form.get('method', 'GET'),
                "inputs": []
            }
            
            for input_elem in form.find_all(['input', 'select', 'textarea']):
                input_info = {
                    "type": input_elem.get('type', 'text'),
                    "name": input_elem.get('name', ''),
                    "placeholder": input_elem.get('placeholder', ''),
                    "required": input_elem.has_attr('required')
                }
                form_info["inputs"].append(input_info)
            
            forms.append(form_info)
        
        return forms
    
    async def _suggest_selectors(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Suggest CSS selectors based on page structure"""
        selectors = []
        
        # Look for common content patterns
        
        # Titles
        title_elements = soup.find_all(['h1', 'h2', 'h3'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['title', 'heading', 'name']
        ))
        if title_elements:
            selectors.append({
                "name": "title",
                "selector": f".{title_elements[0].get('class', [''])[0]}",
                "type": "text",
                "confidence": 0.8
            })
        
        # Descriptions/Content
        content_elements = soup.find_all(['p', 'div'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['description', 'content', 'summary', 'excerpt']
        ))
        if content_elements:
            selectors.append({
                "name": "description",
                "selector": f".{content_elements[0].get('class', [''])[0]}",
                "type": "text",
                "confidence": 0.7
            })
        
        # Links
        link_elements = soup.find_all('a', class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['link', 'url', 'read-more']
        ))
        if link_elements:
            selectors.append({
                "name": "link",
                "selector": f"a.{link_elements[0].get('class', [''])[0]}",
                "type": "link",
                "confidence": 0.6
            })
        
        # Images
        img_elements = soup.find_all('img', class_=lambda x: x)
        if img_elements:
            selectors.append({
                "name": "image",
                "selector": f"img.{img_elements[0].get('class', [''])[0]}",
                "type": "image",
                "confidence": 0.5
            })
        
        return selectors
    
    async def _detect_load_type(self, url: str) -> str:
        """Detect if website uses static or dynamic loading"""
        try:
            # Simple heuristic: check if content changes with JavaScript disabled
            response = self.session.get(url, headers={'User-Agent': self.user_agent.random})
            static_content_length = len(response.content)
            
            # If content is very small, likely dynamic
            if static_content_length < 10000:
                return "dynamic"
            
            # Check for common SPA frameworks
            if any(framework in response.text.lower() for framework in ['react', 'angular', 'vue', 'spa']):
                return "dynamic"
            
            return "static"
            
        except Exception:
            return "static"  # Default to static
    
    async def _estimate_item_count(self, soup: BeautifulSoup) -> int:
        """Estimate number of items on the page"""
        # Count common item containers
        items = soup.find_all(['article', 'div', 'li'], class_=lambda x: x and any(
            keyword in x.lower() for keyword in ['item', 'post', 'product', 'card', 'entry']
        ))
        
        return len(items)
    
    async def _check_robots_txt(self, url: str) -> Dict[str, Any]:
        """Check robots.txt for scraping permissions"""
        try:
            parsed_url = urlparse(url)
            robots_url = f"{parsed_url.scheme}://{parsed_url.netloc}/robots.txt"
            
            response = self.session.get(robots_url)
            if response.status_code == 200:
                return {
                    "exists": True,
                    "content": response.text[:1000],  # First 1000 chars
                    "allows_scraping": "Disallow: /" not in response.text
                }
            else:
                return {"exists": False, "allows_scraping": True}
                
        except Exception:
            return {"exists": False, "allows_scraping": True}
    
    async def _detect_rate_limits(self, response) -> Dict[str, Any]:
        """Detect rate limiting information from response headers"""
        rate_limit_info = {}
        
        headers = response.headers
        
        # Common rate limit headers
        if 'X-RateLimit-Limit' in headers:
            rate_limit_info['limit'] = headers['X-RateLimit-Limit']
        
        if 'X-RateLimit-Remaining' in headers:
            rate_limit_info['remaining'] = headers['X-RateLimit-Remaining']
        
        if 'X-RateLimit-Reset' in headers:
            rate_limit_info['reset'] = headers['X-RateLimit-Reset']
        
        if 'Retry-After' in headers:
            rate_limit_info['retry_after'] = headers['Retry-After']
        
        return rate_limit_info
    
    async def _has_infinite_scroll(self) -> bool:
        """Check if page has infinite scroll"""
        try:
            # Simple check for infinite scroll indicators
            scroll_indicators = self.driver.find_elements(By.CSS_SELECTOR, 
                "[data-testid*='infinite'], [class*='infinite'], [id*='infinite']")
            return len(scroll_indicators) > 0
        except Exception:
            return False
    
    async def _handle_infinite_scroll(self, max_items: int):
        """Handle infinite scroll to load more content"""
        try:
            last_height = self.driver.execute_script("return document.body.scrollHeight")
            items_loaded = 0
            
            while items_loaded < max_items:
                # Scroll to bottom
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                await asyncio.sleep(2)
                
                # Check if new content loaded
                new_height = self.driver.execute_script("return document.body.scrollHeight")
                if new_height == last_height:
                    break  # No more content to load
                
                last_height = new_height
                items_loaded += 10  # Estimate items loaded per scroll
                
        except Exception as e:
            logger.warning(f"Error handling infinite scroll: {e}")
    
    async def _find_container_selector(self) -> str:
        """Find the best container selector for items"""
        # Common container patterns
        container_patterns = [
            "[class*='item']",
            "[class*='post']",
            "[class*='card']",
            "[class*='product']",
            "article",
            ".entry",
            ".listing"
        ]
        
        for pattern in container_patterns:
            elements = self.driver.find_elements(By.CSS_SELECTOR, pattern)
            if len(elements) > 1:  # Found multiple items
                return pattern
        
        return "div"  # Fallback
    
    async def _find_container_selector_bs4(self, soup: BeautifulSoup) -> str:
        """Find the best container selector for BeautifulSoup"""
        # Similar logic for BeautifulSoup
        container_patterns = [
            {'class': lambda x: x and 'item' in ' '.join(x).lower()},
            {'class': lambda x: x and 'post' in ' '.join(x).lower()},
            {'class': lambda x: x and 'card' in ' '.join(x).lower()},
            {'class': lambda x: x and 'product' in ' '.join(x).lower()}
        ]
        
        for pattern in container_patterns:
            elements = soup.find_all('div', pattern)
            if len(elements) > 1:
                return f".{elements[0].get('class', [''])[0]}"
        
        # Check for articles
        articles = soup.find_all('article')
        if len(articles) > 1:
            return 'article'
        
        return 'div'  # Fallback
    
    async def _extract_field_value(self, container, selector: str, field_type: str) -> str:
        """Extract field value from container using Selenium"""
        try:
            element = container.find_element(By.CSS_SELECTOR, selector)
            
            if field_type == "text":
                return element.text.strip()
            elif field_type == "link":
                return element.get_attribute("href") or ""
            elif field_type == "image":
                return element.get_attribute("src") or ""
            elif field_type == "attribute":
                return element.get_attribute("data-value") or ""
            else:
                return element.text.strip()
                
        except NoSuchElementException:
            return ""
    
    async def _extract_field_value_bs4(self, container, selector: str, field_type: str) -> str:
        """Extract field value from container using BeautifulSoup"""
        try:
            element = container.select_one(selector)
            if not element:
                return ""
            
            if field_type == "text":
                return element.get_text(strip=True)
            elif field_type == "link":
                return element.get("href", "")
            elif field_type == "image":
                return element.get("src", "")
            elif field_type == "attribute":
                return element.get("data-value", "")
            else:
                return element.get_text(strip=True)
                
        except Exception:
            return ""
    
    def _extract_title(self, element) -> str:
        """Extract title from element"""
        title_selectors = ['h1', 'h2', 'h3', '.title', '.heading', '.name']
        
        for selector in title_selectors:
            title_elem = element.select_one(selector)
            if title_elem:
                return title_elem.get_text(strip=True)
        
        return ""
    
    def _extract_content(self, element) -> str:
        """Extract content from element"""
        content_selectors = ['p', '.content', '.description', '.summary', '.excerpt']
        
        content_parts = []
        for selector in content_selectors:
            content_elems = element.select(selector)
            for elem in content_elems:
                text = elem.get_text(strip=True)
                if text and len(text) > 20:  # Only meaningful content
                    content_parts.append(text)
        
        return ' '.join(content_parts)
    
    def _extract_links(self, element) -> List[str]:
        """Extract links from element"""
        links = []
        for link in element.find_all('a', href=True):
            href = link['href']
            if href.startswith('http'):
                links.append(href)
        
        return links
    
    def _extract_images(self, element) -> List[str]:
        """Extract images from element"""
        images = []
        for img in element.find_all('img', src=True):
            src = img['src']
            if src.startswith('http'):
                images.append(src)
        
        return images
    
    async def close(self):
        """Close the driver and session"""
        if self.driver:
            self.driver.quit()
            logger.info("Generic scraper driver closed")
        
        self.session.close()
    
    def __del__(self):
        """Cleanup on destruction"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
