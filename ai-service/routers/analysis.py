from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, HttpUrl
from typing import Dict, List, Optional
from loguru import logger

from services.website_analyzer import WebsiteAnalyzer
from middleware.auth import verify_token

router = APIRouter()

class AnalysisRequest(BaseModel):
    url: HttpUrl
    platform: Optional[str] = "generic"
    deep_analysis: bool = False

class AnalysisResponse(BaseModel):
    success: bool
    data: Optional[Dict] = None
    error: Optional[str] = None

@router.post("/analyze-url", response_model=AnalysisResponse)
async def analyze_url(
    request: AnalysisRequest,
    auth_data: dict = Depends(verify_token)
):
    """Analyze a website URL and detect its structure"""
    try:
        logger.info(f"Analyzing URL: {request.url} for user: {auth_data['user_id']}")
        
        analyzer = WebsiteAnalyzer()
        result = await analyzer.analyze_website(
            str(request.url),
            platform=request.platform,
            deep_analysis=request.deep_analysis
        )
        
        return AnalysisResponse(success=True, data=result)
        
    except Exception as e:
        logger.error(f"URL analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/detect-platform", response_model=AnalysisResponse)
async def detect_platform(
    request: AnalysisRequest,
    auth_data: dict = Depends(verify_token)
):
    """Detect the platform type of a given URL"""
    try:
        logger.info(f"Detecting platform for URL: {request.url}")
        
        analyzer = WebsiteAnalyzer()
        platform = await analyzer.detect_platform(str(request.url))
        
        return AnalysisResponse(
            success=True,
            data={"platform": platform, "url": str(request.url)}
        )
        
    except Exception as e:
        logger.error(f"Platform detection failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/suggest-filters", response_model=AnalysisResponse)
async def suggest_filters(
    request: AnalysisRequest,
    auth_data: dict = Depends(verify_token)
):
    """Suggest scraping filters based on website analysis"""
    try:
        logger.info(f"Suggesting filters for URL: {request.url}")
        
        analyzer = WebsiteAnalyzer()
        filters = await analyzer.suggest_filters(
            str(request.url),
            platform=request.platform
        )
        
        return AnalysisResponse(success=True, data={"filters": filters})
        
    except Exception as e:
        logger.error(f"Filter suggestion failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
