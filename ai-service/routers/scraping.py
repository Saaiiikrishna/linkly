from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, HttpUrl
from typing import Dict, List, Optional, Any
from loguru import logger

from services.scraper_service import ScraperService
from middleware.auth import verify_token

router = APIRouter()

class ScrapeRequest(BaseModel):
    url: HttpUrl
    platform: str = "generic"
    filters: List[Dict[str, Any]] = []
    max_items: Optional[int] = 100
    authentication: Optional[Dict[str, Any]] = None

class ScrapeResponse(BaseModel):
    success: bool
    data: Optional[Dict] = None
    error: Optional[str] = None

@router.post("/scrape", response_model=ScrapeResponse)
async def scrape_website(
    request: ScrapeRequest,
    auth_data: dict = Depends(verify_token)
):
    """Scrape a website with given configuration"""
    try:
        logger.info(f"Starting scrape for URL: {request.url} by user: {auth_data['user_id']}")
        
        scraper = ScraperService()
        result = await scraper.scrape_website(
            url=str(request.url),
            platform=request.platform,
            filters=request.filters,
            max_items=request.max_items,
            authentication=request.authentication
        )
        
        return ScrapeResponse(success=True, data=result)
        
    except Exception as e:
        logger.error(f"Scraping failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/test-scrape", response_model=ScrapeResponse)
async def test_scrape(
    request: ScrapeRequest,
    auth_data: dict = Depends(verify_token)
):
    """Test scraping configuration with limited results"""
    try:
        logger.info(f"Test scraping URL: {request.url}")
        
        # Limit test scraping to 5 items
        test_request = request.copy()
        test_request.max_items = min(request.max_items or 5, 5)
        
        scraper = ScraperService()
        result = await scraper.scrape_website(
            url=str(test_request.url),
            platform=test_request.platform,
            filters=test_request.filters,
            max_items=test_request.max_items,
            authentication=test_request.authentication,
            test_mode=True
        )
        
        return ScrapeResponse(success=True, data=result)
        
    except Exception as e:
        logger.error(f"Test scraping failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
