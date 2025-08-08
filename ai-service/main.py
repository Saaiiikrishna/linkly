from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
import os
import time
from dotenv import load_dotenv
from loguru import logger
import sys

from routers import analysis, scraping, ai_processing
from core.config import settings
from core.database import init_db
from core.redis_client import init_redis
from middleware.auth import verify_token
from middleware.logging import setup_logging

# Load environment variables
load_dotenv("../.env")

# Setup logging
setup_logging()

# Create FastAPI app
app = FastAPI(
    title="Linkly AI Service",
    description="AI-powered web scraping and analysis service",
    version="1.0.0",
    docs_url="/docs" if settings.ENVIRONMENT == "development" else None,
    redoc_url="/redoc" if settings.ENVIRONMENT == "development" else None,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.ENVIRONMENT == "development" else [settings.BACKEND_URL, settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check endpoint
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "linkly-ai-service",
        "version": "1.0.0",
        "environment": settings.ENVIRONMENT,
    }

# Test endpoint without authentication for demo
@app.post("/test-analyze")
async def test_analyze_url(request: dict):
    """Test endpoint for website analysis without authentication"""
    try:
        from services.website_analyzer import WebsiteAnalyzer

        url = request.get("url")
        platform = request.get("platform", "generic")

        if not url:
            return {"success": False, "error": "URL is required"}

        analyzer = WebsiteAnalyzer()
        result = await analyzer.analyze_website(url, platform)

        return {
            "success": True,
            "data": result,
            "message": f"Successfully analyzed {platform} website"
        }

    except Exception as e:
        logger.error(f"Test analysis failed: {e}")
        return {"success": False, "error": str(e)}

# Test scraping endpoint without authentication
@app.post("/test-scrape")
async def test_scrape_website(request: dict):
    """Test endpoint for website scraping without authentication"""
    try:
        from services.scraper_service import ScraperService

        url = request.get("url")
        platform = request.get("platform", "generic")
        max_items = request.get("max_items", 5)  # Limit for demo
        test_mode = request.get("test_mode", True)

        if not url:
            return {"success": False, "error": "URL is required"}

        scraper_service = ScraperService()
        result = await scraper_service.scrape_website(
            url=url,
            platform=platform,
            max_items=max_items,
            test_mode=test_mode
        )

        return {
            "success": True,
            "data": result,
            "message": f"Successfully scraped {result.get('total_items', 0)} items from {platform} website"
        }

    except Exception as e:
        logger.error(f"Test scraping failed: {e}")
        return {"success": False, "error": str(e)}

# Real LinkedIn scraping endpoint for testing
@app.post("/test-linkedin-real")
async def test_linkedin_real_scraping(request: dict):
    """Test endpoint for REAL LinkedIn scraping with authentication"""
    try:
        from platforms.linkedin_scraper import LinkedInScraper

        email = request.get("email")
        password = request.get("password")
        search_query = request.get("search_query", "CEO India")
        max_results = request.get("max_results", 10)

        if not email or not password:
            return {"success": False, "error": "LinkedIn email and password are required"}

        logger.info(f"Starting REAL LinkedIn scraping for: {search_query}")

        scraper = LinkedInScraper()

        try:
            # Initialize driver
            await scraper.initialize_driver(headless=False)  # Non-headless for testing

            # Login to LinkedIn
            login_success = await scraper.login(email, password)
            if not login_success:
                return {"success": False, "error": "LinkedIn login failed"}

            # Search for profiles
            if "ceo" in search_query.lower() and "india" in search_query.lower():
                profiles = await scraper.search_ceos_in_india(max_results)
            else:
                profiles = await scraper.search_profiles(search_query, max_results)

            # Close driver
            await scraper.close()

            return {
                "success": True,
                "data": {
                    "profiles": profiles,
                    "total_found": len(profiles),
                    "search_query": search_query,
                    "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S")
                },
                "message": f"Successfully scraped {len(profiles)} real LinkedIn profiles"
            }

        except Exception as e:
            await scraper.close()
            raise e

    except Exception as e:
        logger.error(f"Real LinkedIn scraping failed: {e}")
        return {"success": False, "error": str(e)}

# Real LinkedIn scraping with AI analysis
@app.post("/linkedin-scrape-and-analyze")
async def linkedin_scrape_and_analyze(request: dict):
    """Complete LinkedIn scraping with real AI analysis for CEO verification"""
    try:
        from platforms.linkedin_scraper import LinkedInScraper
        from services.ai_service import AIService

        email = request.get("email")
        password = request.get("password")
        search_query = request.get("search_query", "CEO India")
        max_results = request.get("max_results", 10)
        min_confidence = request.get("min_confidence", 0.7)
        ceos_only = request.get("ceos_only", True)

        if not email or not password:
            return {"success": False, "error": "LinkedIn email and password are required"}

        logger.info(f"Starting COMPLETE LinkedIn scraping + AI analysis for: {search_query}")

        scraper = LinkedInScraper()
        ai_service = AIService()

        try:
            # Step 1: Scrape LinkedIn profiles
            logger.info("Step 1: Scraping LinkedIn profiles...")
            await scraper.initialize_driver(headless=False)

            login_success = await scraper.login(email, password)
            if not login_success:
                return {"success": False, "error": "LinkedIn login failed"}

            if "ceo" in search_query.lower() and "india" in search_query.lower():
                profiles = await scraper.search_ceos_in_india(max_results)
            else:
                profiles = await scraper.search_profiles(search_query, max_results)

            await scraper.close()

            if not profiles:
                return {"success": False, "error": "No profiles found"}

            logger.info(f"Scraped {len(profiles)} profiles")

            # Step 2: AI Analysis
            logger.info("Step 2: Analyzing profiles with AI...")

            if ceos_only:
                # Filter for high-confidence CEOs
                ceo_profiles = await ai_service.filter_ceo_profiles(profiles, min_confidence)

                analyses = []
                for profile, analysis in ceo_profiles:
                    analyses.append({
                        "profile": profile,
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
                        }
                    })
            else:
                # Analyze all profiles
                profile_analyses = await ai_service.batch_analyze_profiles(profiles)

                analyses = []
                for profile, analysis in zip(profiles, profile_analyses):
                    analyses.append({
                        "profile": profile,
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
                        }
                    })

            # Generate summary
            from services.ai_service import ProfileAnalysis
            analysis_objects = [ProfileAnalysis(**a["analysis"]) for a in analyses]
            summary = ai_service.get_analysis_summary(analysis_objects)

            logger.info(f"Analysis completed: {len(analyses)} profiles analyzed, {summary.get('ceo_count', 0)} CEOs found")

            return {
                "success": True,
                "data": {
                    "profiles_analyzed": analyses,
                    "summary": summary,
                    "search_query": search_query,
                    "total_scraped": len(profiles),
                    "total_analyzed": len(analyses),
                    "analysis_timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
                },
                "message": f"Successfully scraped {len(profiles)} profiles and analyzed {len(analyses)} with AI"
            }

        except Exception as e:
            await scraper.close()
            raise e

    except Exception as e:
        logger.error(f"Complete LinkedIn scraping + analysis failed: {e}")
        return {"success": False, "error": str(e)}

# Export endpoints
@app.post("/export-data")
async def export_profile_data(request: dict):
    """Export profile data to various formats (CSV, Excel, JSON)"""
    try:
        from services.export_service import ExportService

        profiles_data = request.get("profiles_data", [])
        export_format = request.get("format", "csv").lower()
        filename = request.get("filename")

        if not profiles_data:
            return {"success": False, "error": "No profile data provided"}

        if export_format not in ["csv", "excel", "json"]:
            return {"success": False, "error": "Unsupported export format. Use: csv, excel, or json"}

        logger.info(f"Exporting {len(profiles_data)} profiles to {export_format} format")

        export_service = ExportService()

        if export_format == "csv":
            filepath = export_service.export_to_csv(profiles_data, filename)
        elif export_format == "excel":
            filepath = export_service.export_to_excel(profiles_data, filename)
        elif export_format == "json":
            filepath = export_service.export_to_json(profiles_data, filename)

        return {
            "success": True,
            "data": {
                "filepath": filepath,
                "filename": os.path.basename(filepath),
                "format": export_format,
                "total_profiles": len(profiles_data),
                "exported_at": time.strftime("%Y-%m-%d %H:%M:%S")
            },
            "message": f"Successfully exported {len(profiles_data)} profiles to {export_format} format"
        }

    except Exception as e:
        logger.error(f"Data export failed: {e}")
        return {"success": False, "error": str(e)}

@app.get("/download-export/{filename}")
async def download_export_file(filename: str):
    """Download exported file"""
    try:
        from fastapi.responses import FileResponse

        export_dir = "exports"
        filepath = os.path.join(export_dir, filename)

        if not os.path.exists(filepath):
            raise HTTPException(status_code=404, detail="Export file not found")

        # Determine media type based on file extension
        if filename.endswith('.csv'):
            media_type = 'text/csv'
        elif filename.endswith('.xlsx'):
            media_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        elif filename.endswith('.json'):
            media_type = 'application/json'
        else:
            media_type = 'application/octet-stream'

        return FileResponse(
            path=filepath,
            filename=filename,
            media_type=media_type
        )

    except Exception as e:
        logger.error(f"File download failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Include routers
app.include_router(
    analysis.router,
    prefix="/api/analysis",
    tags=["Website Analysis"],
    dependencies=[Depends(verify_token)]
)

app.include_router(
    scraping.router,
    prefix="/api/scraping",
    tags=["Web Scraping"],
    dependencies=[Depends(verify_token)]
)

app.include_router(
    ai_processing.router,
    prefix="/api/ai",
    tags=["AI Processing"],
    dependencies=[Depends(verify_token)]
)

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Global exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": {
                "message": "Internal server error",
                "type": type(exc).__name__,
            }
        }
    )

# Startup event
@app.on_event("startup")
async def startup_event():
    logger.info("Starting Linkly AI Service...")
    
    try:
        # Initialize database connection (skip for now)
        # await init_db()
        logger.info("Database connection skipped for development")

        # Initialize Redis connection (skip for now)
        # await init_redis()
        logger.info("Redis connection skipped for development")
        
        # Install Playwright browsers if needed
        try:
            from playwright.async_api import async_playwright
            logger.info("Playwright is available")
        except ImportError:
            logger.warning("Playwright not available, some features may be limited")
        
        logger.info("AI Service startup completed successfully")
        
    except Exception as e:
        logger.error(f"Failed to start AI Service: {e}")
        sys.exit(1)

# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down Linkly AI Service...")
    # Add cleanup code here if needed

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.getenv("AI_SERVICE_PORT", 8001)),
        reload=settings.ENVIRONMENT == "development",
        log_level="info",
    )
