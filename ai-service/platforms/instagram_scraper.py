import asyncio
import json
import time
from typing import Dict, List, Optional, Any
from urllib.parse import urlparse
from loguru import logger
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from fake_useragent import UserAgent

class InstagramScraper:
    """Advanced Instagram scraper for profiles, posts, and hashtag content"""
    
    def __init__(self):
        self.driver = None
        self.wait = None
        self.user_agent = UserAgent()
        self.session_cookies = None
        
    async def initialize_driver(self, headless: bool = True):
        """Initialize Chrome driver with anti-detection measures"""
        try:
            chrome_options = Options()
            
            if headless:
                chrome_options.add_argument("--headless")
            
            # Anti-detection measures
            chrome_options.add_argument(f"--user-agent={self.user_agent.random}")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # Mobile user agent for better Instagram compatibility
            mobile_ua = "Mozilla/5.0 (iPhone; CPU iPhone OS 14_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0.3 Mobile/15E148 Safari/604.1"
            chrome_options.add_argument(f"--user-agent={mobile_ua}")
            chrome_options.add_argument("--window-size=375,812")  # iPhone dimensions
            
            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            self.wait = WebDriverWait(self.driver, 10)
            logger.info("Instagram scraper driver initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize driver: {e}")
            raise
    
    async def login(self, username: str, password: str) -> bool:
        """Login to Instagram with credentials"""
        try:
            logger.info("Attempting Instagram login")
            self.driver.get("https://www.instagram.com/accounts/login/")
            
            # Wait for login form
            await asyncio.sleep(3)
            
            username_field = self.wait.until(EC.presence_of_element_located((By.NAME, "username")))
            password_field = self.driver.find_element(By.NAME, "password")
            
            # Human-like typing simulation
            await self._human_type(username_field, username)
            await asyncio.sleep(1)
            await self._human_type(password_field, password)
            await asyncio.sleep(1)
            
            # Click login button
            login_button = self.driver.find_element(By.CSS_SELECTOR, "button[type='submit']")
            login_button.click()
            
            # Wait for successful login
            try:
                self.wait.until(EC.url_contains("instagram.com"))
                await asyncio.sleep(3)
                
                # Handle "Save Login Info" popup
                try:
                    not_now_button = self.driver.find_element(By.XPATH, "//button[contains(text(), 'Not Now')]")
                    not_now_button.click()
                    await asyncio.sleep(2)
                except NoSuchElementException:
                    pass
                
                # Handle "Turn on Notifications" popup
                try:
                    not_now_button = self.driver.find_element(By.XPATH, "//button[contains(text(), 'Not Now')]")
                    not_now_button.click()
                    await asyncio.sleep(2)
                except NoSuchElementException:
                    pass
                
                logger.info("Instagram login successful")
                self.session_cookies = self.driver.get_cookies()
                return True
                
            except TimeoutException:
                logger.error("Login failed - invalid credentials or blocked")
                return False
                
        except Exception as e:
            logger.error(f"Login error: {e}")
            return False
    
    async def scrape_profile(self, username: str) -> Dict[str, Any]:
        """Scrape Instagram profile information"""
        try:
            logger.info(f"Scraping Instagram profile: {username}")
            profile_url = f"https://www.instagram.com/{username}/"
            self.driver.get(profile_url)
            
            await asyncio.sleep(3)
            
            profile_data = {
                "username": username,
                "url": profile_url,
                "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "display_name": await self._extract_display_name(),
                "bio": await self._extract_bio(),
                "followers_count": await self._extract_followers_count(),
                "following_count": await self._extract_following_count(),
                "posts_count": await self._extract_posts_count(),
                "profile_image": await self._extract_profile_image(),
                "is_verified": await self._check_verified(),
                "is_private": await self._check_private(),
                "external_url": await self._extract_external_url(),
                "recent_posts": await self._extract_recent_posts()
            }
            
            logger.info(f"Successfully scraped profile: {username}")
            return profile_data
            
        except Exception as e:
            logger.error(f"Profile scraping error: {e}")
            return {"username": username, "error": str(e)}
    
    async def scrape_hashtag(self, hashtag: str, max_posts: int = 50) -> List[Dict[str, Any]]:
        """Scrape posts from a hashtag"""
        try:
            logger.info(f"Scraping hashtag: #{hashtag}")
            hashtag_url = f"https://www.instagram.com/explore/tags/{hashtag}/"
            self.driver.get(hashtag_url)
            
            await asyncio.sleep(3)
            
            posts = []
            
            # Get initial posts
            post_links = self.driver.find_elements(By.CSS_SELECTOR, "article a")
            
            for i, link in enumerate(post_links[:max_posts]):
                if len(posts) >= max_posts:
                    break
                    
                try:
                    post_url = link.get_attribute("href")
                    post_data = await self._scrape_single_post(post_url)
                    if post_data:
                        posts.append(post_data)
                        
                    # Random delay between posts
                    await asyncio.sleep(1 + (i * 0.2))
                    
                except Exception as e:
                    logger.warning(f"Error scraping post: {e}")
                    continue
            
            logger.info(f"Scraped {len(posts)} posts from #{hashtag}")
            return posts
            
        except Exception as e:
            logger.error(f"Hashtag scraping error: {e}")
            return []
    
    async def scrape_user_posts(self, username: str, max_posts: int = 20) -> List[Dict[str, Any]]:
        """Scrape recent posts from a user"""
        try:
            logger.info(f"Scraping posts from user: {username}")
            profile_url = f"https://www.instagram.com/{username}/"
            self.driver.get(profile_url)
            
            await asyncio.sleep(3)
            
            posts = []
            
            # Get post links from profile grid
            post_links = self.driver.find_elements(By.CSS_SELECTOR, "article a")
            
            for i, link in enumerate(post_links[:max_posts]):
                if len(posts) >= max_posts:
                    break
                    
                try:
                    post_url = link.get_attribute("href")
                    post_data = await self._scrape_single_post(post_url)
                    if post_data:
                        posts.append(post_data)
                        
                    # Random delay between posts
                    await asyncio.sleep(1 + (i * 0.2))
                    
                except Exception as e:
                    logger.warning(f"Error scraping post: {e}")
                    continue
            
            logger.info(f"Scraped {len(posts)} posts from {username}")
            return posts
            
        except Exception as e:
            logger.error(f"User posts scraping error: {e}")
            return []
    
    async def _scrape_single_post(self, post_url: str) -> Optional[Dict[str, Any]]:
        """Scrape data from a single Instagram post"""
        try:
            self.driver.get(post_url)
            await asyncio.sleep(2)
            
            post_data = {
                "url": post_url,
                "caption": await self._extract_post_caption(),
                "likes_count": await self._extract_likes_count(),
                "comments_count": await self._extract_comments_count(),
                "timestamp": await self._extract_post_timestamp(),
                "author": await self._extract_post_author(),
                "hashtags": await self._extract_hashtags(),
                "mentions": await self._extract_mentions(),
                "location": await self._extract_location(),
                "media_type": await self._detect_media_type(),
                "media_urls": await self._extract_media_urls()
            }
            
            return post_data
            
        except Exception as e:
            logger.warning(f"Error scraping single post: {e}")
            return None
    
    async def _extract_display_name(self) -> str:
        """Extract display name from profile"""
        try:
            name_element = self.driver.find_element(By.CSS_SELECTOR, "h2.x1lliihq")
            return name_element.text.strip()
        except NoSuchElementException:
            return ""
    
    async def _extract_bio(self) -> str:
        """Extract bio from profile"""
        try:
            bio_element = self.driver.find_element(By.CSS_SELECTOR, "h1 + div")
            return bio_element.text.strip()
        except NoSuchElementException:
            return ""
    
    async def _extract_followers_count(self) -> str:
        """Extract followers count"""
        try:
            followers_element = self.driver.find_element(By.XPATH, "//a[contains(@href, '/followers/')]/span")
            return followers_element.text.strip()
        except NoSuchElementException:
            return "0"
    
    async def _extract_following_count(self) -> str:
        """Extract following count"""
        try:
            following_element = self.driver.find_element(By.XPATH, "//a[contains(@href, '/following/')]/span")
            return following_element.text.strip()
        except NoSuchElementException:
            return "0"
    
    async def _extract_posts_count(self) -> str:
        """Extract posts count"""
        try:
            posts_element = self.driver.find_element(By.CSS_SELECTOR, "div.-nal3 span")
            return posts_element.text.strip()
        except NoSuchElementException:
            return "0"
    
    async def _extract_profile_image(self) -> str:
        """Extract profile image URL"""
        try:
            img_element = self.driver.find_element(By.CSS_SELECTOR, "img[data-testid='user-avatar']")
            return img_element.get_attribute("src")
        except NoSuchElementException:
            return ""
    
    async def _check_verified(self) -> bool:
        """Check if profile is verified"""
        try:
            self.driver.find_element(By.CSS_SELECTOR, "span[data-testid='verified-icon']")
            return True
        except NoSuchElementException:
            return False
    
    async def _check_private(self) -> bool:
        """Check if profile is private"""
        try:
            self.driver.find_element(By.XPATH, "//*[contains(text(), 'This account is private')]")
            return True
        except NoSuchElementException:
            return False
    
    async def _extract_external_url(self) -> str:
        """Extract external URL from bio"""
        try:
            url_element = self.driver.find_element(By.CSS_SELECTOR, "a[href*='l.instagram.com']")
            return url_element.get_attribute("href")
        except NoSuchElementException:
            return ""
    
    async def _extract_recent_posts(self) -> List[str]:
        """Extract URLs of recent posts"""
        post_urls = []
        try:
            post_links = self.driver.find_elements(By.CSS_SELECTOR, "article a")
            for link in post_links[:12]:  # Get up to 12 recent posts
                post_urls.append(link.get_attribute("href"))
        except Exception:
            pass
        
        return post_urls
    
    async def _extract_post_caption(self) -> str:
        """Extract caption from post"""
        try:
            caption_element = self.driver.find_element(By.CSS_SELECTOR, "article div[data-testid='post-caption'] span")
            return caption_element.text.strip()
        except NoSuchElementException:
            return ""
    
    async def _extract_likes_count(self) -> str:
        """Extract likes count from post"""
        try:
            likes_element = self.driver.find_element(By.CSS_SELECTOR, "button span[data-testid='like-count']")
            return likes_element.text.strip()
        except NoSuchElementException:
            return "0"
    
    async def _extract_comments_count(self) -> str:
        """Extract comments count from post"""
        try:
            comments_element = self.driver.find_element(By.CSS_SELECTOR, "span[data-testid='comments-count']")
            return comments_element.text.strip()
        except NoSuchElementException:
            return "0"
    
    async def _extract_post_timestamp(self) -> str:
        """Extract post timestamp"""
        try:
            time_element = self.driver.find_element(By.CSS_SELECTOR, "time")
            return time_element.get_attribute("datetime")
        except NoSuchElementException:
            return ""
    
    async def _extract_post_author(self) -> str:
        """Extract post author username"""
        try:
            author_element = self.driver.find_element(By.CSS_SELECTOR, "article header a")
            return author_element.get_attribute("href").split("/")[-2]
        except NoSuchElementException:
            return ""
    
    async def _extract_hashtags(self) -> List[str]:
        """Extract hashtags from post caption"""
        hashtags = []
        try:
            caption = await self._extract_post_caption()
            words = caption.split()
            hashtags = [word for word in words if word.startswith("#")]
        except Exception:
            pass
        
        return hashtags
    
    async def _extract_mentions(self) -> List[str]:
        """Extract mentions from post caption"""
        mentions = []
        try:
            caption = await self._extract_post_caption()
            words = caption.split()
            mentions = [word for word in words if word.startswith("@")]
        except Exception:
            pass
        
        return mentions
    
    async def _extract_location(self) -> str:
        """Extract location from post"""
        try:
            location_element = self.driver.find_element(By.CSS_SELECTOR, "article header div[data-testid='location']")
            return location_element.text.strip()
        except NoSuchElementException:
            return ""
    
    async def _detect_media_type(self) -> str:
        """Detect if post is image, video, or carousel"""
        try:
            if self.driver.find_elements(By.CSS_SELECTOR, "video"):
                return "video"
            elif self.driver.find_elements(By.CSS_SELECTOR, "button[aria-label='Next']"):
                return "carousel"
            else:
                return "image"
        except Exception:
            return "unknown"
    
    async def _extract_media_urls(self) -> List[str]:
        """Extract media URLs from post"""
        media_urls = []
        try:
            # Extract image URLs
            img_elements = self.driver.find_elements(By.CSS_SELECTOR, "article img")
            for img in img_elements:
                src = img.get_attribute("src")
                if src and "instagram.com" in src:
                    media_urls.append(src)
            
            # Extract video URLs
            video_elements = self.driver.find_elements(By.CSS_SELECTOR, "article video")
            for video in video_elements:
                src = video.get_attribute("src")
                if src:
                    media_urls.append(src)
                    
        except Exception:
            pass
        
        return media_urls
    
    async def _human_type(self, element, text: str):
        """Simulate human-like typing"""
        for char in text:
            element.send_keys(char)
            await asyncio.sleep(0.05 + (0.1 * asyncio.get_event_loop().time() % 0.1))
    
    async def close(self):
        """Close the driver"""
        if self.driver:
            self.driver.quit()
            logger.info("Instagram scraper driver closed")
    
    def __del__(self):
        """Cleanup on destruction"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
