from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Dict, List, Optional, Any
from loguru import logger
import time

from services.ai_processor import AIProcessor
from services.ai_service import AIService, ProfileAnalysis
from middleware.auth import verify_token

router = APIRouter()

class ProcessDataRequest(BaseModel):
    data: List[Dict[str, Any]]
    processing_type: str = "general"
    options: Optional[Dict[str, Any]] = {}

class ProcessDataResponse(BaseModel):
    success: bool
    data: Optional[Dict] = None
    error: Optional[str] = None

class ProfileAnalysisRequest(BaseModel):
    profiles: List[Dict[str, Any]]
    min_confidence: Optional[float] = 0.7
    filter_ceos_only: Optional[bool] = False

class ProfileAnalysisResponse(BaseModel):
    success: bool
    analyses: Optional[List[Dict[str, Any]]] = None
    summary: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

@router.post("/process-data", response_model=ProcessDataResponse)
async def process_scraped_data(
    request: ProcessDataRequest,
    auth_data: dict = Depends(verify_token)
):
    """Process scraped data using AI"""
    try:
        logger.info(f"Processing {len(request.data)} items for user: {auth_data['user_id']}")
        
        processor = AIProcessor()
        result = await processor.process_data(
            data=request.data,
            processing_type=request.processing_type,
            options=request.options
        )
        
        return ProcessDataResponse(success=True, data=result)
        
    except Exception as e:
        logger.error(f"AI processing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/analyze-content", response_model=ProcessDataResponse)
async def analyze_content(
    request: ProcessDataRequest,
    auth_data: dict = Depends(verify_token)
):
    """Analyze content using AI models"""
    try:
        logger.info(f"Analyzing content for user: {auth_data['user_id']}")
        
        processor = AIProcessor()
        result = await processor.analyze_content(
            data=request.data,
            options=request.options
        )
        
        return ProcessDataResponse(success=True, data=result)
        
    except Exception as e:
        logger.error(f"Content analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/analyze-profiles", response_model=ProfileAnalysisResponse)
async def analyze_linkedin_profiles(
    request: ProfileAnalysisRequest,
    auth_data: dict = Depends(verify_token)
):
    """Analyze LinkedIn profiles using real AI for CEO verification and lead scoring"""
    try:
        logger.info(f"Analyzing {len(request.profiles)} LinkedIn profiles for user: {auth_data['user_id']}")

        ai_service = AIService()

        if request.filter_ceos_only:
            # Filter for CEOs only
            ceo_profiles = await ai_service.filter_ceo_profiles(
                request.profiles,
                min_confidence=request.min_confidence
            )

            analyses = []
            for profile, analysis in ceo_profiles:
                analysis_dict = {
                    "profile": profile,
                    "is_ceo": analysis.is_ceo,
                    "confidence_score": analysis.confidence_score,
                    "ceo_evidence": analysis.ceo_evidence,
                    "company_info": analysis.company_info,
                    "location_verified": analysis.location_verified,
                    "lead_score": analysis.lead_score,
                    "analysis_summary": analysis.analysis_summary,
                    "recommendations": analysis.recommendations,
                    "data_quality_score": analysis.data_quality_score,
                    "contact_likelihood": analysis.contact_likelihood
                }
                analyses.append(analysis_dict)
        else:
            # Analyze all profiles
            profile_analyses = await ai_service.batch_analyze_profiles(request.profiles)

            analyses = []
            for profile, analysis in zip(request.profiles, profile_analyses):
                analysis_dict = {
                    "profile": profile,
                    "is_ceo": analysis.is_ceo,
                    "confidence_score": analysis.confidence_score,
                    "ceo_evidence": analysis.ceo_evidence,
                    "company_info": analysis.company_info,
                    "location_verified": analysis.location_verified,
                    "lead_score": analysis.lead_score,
                    "analysis_summary": analysis.analysis_summary,
                    "recommendations": analysis.recommendations,
                    "data_quality_score": analysis.data_quality_score,
                    "contact_likelihood": analysis.contact_likelihood
                }
                analyses.append(analysis_dict)

        # Generate summary
        analysis_objects = [ProfileAnalysis(**{k: v for k, v in a.items() if k != "profile"}) for a in analyses]
        summary = ai_service.get_analysis_summary(analysis_objects)

        logger.info(f"Profile analysis completed: {len(analyses)} profiles analyzed, {summary.get('ceo_count', 0)} CEOs found")

        return ProfileAnalysisResponse(
            success=True,
            analyses=analyses,
            summary=summary
        )

    except Exception as e:
        logger.error(f"Profile analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/analyze-single-profile")
async def analyze_single_profile(
    profile_data: Dict[str, Any],
    auth_data: dict = Depends(verify_token)
):
    """Analyze a single LinkedIn profile using real AI"""
    try:
        logger.info(f"Analyzing single profile: {profile_data.get('name', 'Unknown')} for user: {auth_data['user_id']}")

        ai_service = AIService()
        analysis = await ai_service.analyze_profile(profile_data)

        result = {
            "profile": profile_data,
            "analysis": {
                "is_ceo": analysis.is_ceo,
                "confidence_score": analysis.confidence_score,
                "ceo_evidence": analysis.ceo_evidence,
                "company_info": analysis.company_info,
                "location_verified": analysis.location_verified,
                "lead_score": analysis.lead_score,
                "analysis_summary": analysis.analysis_summary,
                "recommendations": analysis.recommendations,
                "data_quality_score": analysis.data_quality_score,
                "contact_likelihood": analysis.contact_likelihood
            },
            "analyzed_at": time.strftime("%Y-%m-%d %H:%M:%S")
        }

        return {"success": True, "data": result}

    except Exception as e:
        logger.error(f"Single profile analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
