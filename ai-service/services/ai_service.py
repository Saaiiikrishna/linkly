"""
Real AI Service for LinkedIn Profile Analysis using OpenAI/Claude
Provides CEO verification, lead scoring, and profile analysis
"""

import os
import json
import time
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import openai
from anthropic import Anthropic
from loguru import logger
import re


class AIProvider(Enum):
    OPENAI = "openai"
    CLAUDE = "claude"


@dataclass
class ProfileAnalysis:
    """Structured profile analysis result"""
    is_ceo: bool
    confidence_score: float
    ceo_evidence: List[str]
    company_info: Dict[str, Any]
    location_verified: bool
    lead_score: float
    analysis_summary: str
    recommendations: List[str]
    data_quality_score: float
    contact_likelihood: float


class AIService:
    """Real AI service for LinkedIn profile analysis"""
    
    def __init__(self):
        self.openai_client = None
        self.claude_client = None
        self.preferred_provider = AIProvider.OPENAI
        self.max_retries = 3
        self.retry_delay = 2
        
        # Analysis configuration
        self.ceo_keywords = [
            "chief executive officer", "ceo", "founder", "co-founder", 
            "president", "managing director", "executive director",
            "chairman", "chairwoman", "owner", "principal"
        ]
        
        self.india_keywords = [
            "india", "mumbai", "delhi", "bangalore", "chennai", "hyderabad",
            "pune", "kolkata", "ahmedabad", "surat", "jaipur", "lucknow",
            "kanpur", "nagpur", "indore", "thane", "bhopal", "visakhapatnam",
            "pimpri", "patna", "vadodara", "ghaziabad", "ludhiana", "agra"
        ]
        
        # Initialize AI clients
        self._initialize_clients()
    
    def _initialize_clients(self):
        """Initialize AI service clients"""
        try:
            # Initialize OpenAI
            openai_api_key = os.getenv("OPENAI_API_KEY")
            if openai_api_key:
                openai.api_key = openai_api_key
                self.openai_client = openai
                logger.info("OpenAI client initialized successfully")
            else:
                logger.warning("OpenAI API key not found in environment variables")
            
            # Initialize Claude
            claude_api_key = os.getenv("ANTHROPIC_API_KEY")
            if claude_api_key:
                self.claude_client = Anthropic(api_key=claude_api_key)
                logger.info("Claude client initialized successfully")
            else:
                logger.warning("Claude API key not found in environment variables")
            
            # Set preferred provider based on availability
            if self.openai_client:
                self.preferred_provider = AIProvider.OPENAI
            elif self.claude_client:
                self.preferred_provider = AIProvider.CLAUDE
            else:
                logger.error("No AI providers available - both OpenAI and Claude API keys missing")
                
        except Exception as e:
            logger.error(f"Failed to initialize AI clients: {e}")
    
    async def analyze_profile(self, profile_data: Dict[str, Any]) -> ProfileAnalysis:
        """Comprehensive profile analysis using AI"""
        try:
            logger.info(f"Analyzing profile: {profile_data.get('name', 'Unknown')}")
            
            # Validate input data
            if not profile_data or not profile_data.get('name'):
                raise ValueError("Profile data must contain at least a name")
            
            # Prepare analysis prompt
            analysis_prompt = self._build_analysis_prompt(profile_data)
            
            # Get AI analysis
            ai_response = await self._get_ai_analysis(analysis_prompt)
            
            # Parse and structure the response
            analysis = self._parse_ai_response(ai_response, profile_data)
            
            logger.info(f"Profile analysis completed for {profile_data.get('name')} - CEO: {analysis.is_ceo}, Score: {analysis.lead_score:.2f}")
            
            return analysis
            
        except Exception as e:
            logger.error(f"Profile analysis failed: {e}")
            # Return fallback analysis
            return self._create_fallback_analysis(profile_data)
    
    def _build_analysis_prompt(self, profile_data: Dict[str, Any]) -> str:
        """Build comprehensive analysis prompt for AI"""
        
        name = profile_data.get('name', 'Unknown')
        headline = profile_data.get('headline', '')
        location = profile_data.get('location', '')
        company = profile_data.get('company', '')
        about = profile_data.get('about', '')
        experience = profile_data.get('experience', [])
        
        prompt = f"""
Analyze this LinkedIn profile and provide a comprehensive assessment:

PROFILE DATA:
Name: {name}
Headline: {headline}
Location: {location}
Company: {company}
About: {about}

EXPERIENCE:
"""
        
        for i, exp in enumerate(experience[:5]):  # Limit to 5 most recent
            prompt += f"{i+1}. {exp.get('title', '')} at {exp.get('company', '')} ({exp.get('duration', '')})\n"
        
        prompt += """

ANALYSIS REQUIREMENTS:
1. CEO VERIFICATION: Determine if this person is a CEO/Founder/Senior Executive
   - Look for CEO, Founder, President, Managing Director, Chairman titles
   - Consider current and past positions
   - Assess company ownership or leadership roles

2. INDIA CONNECTION: Verify if person/company is based in India
   - Check location mentions
   - Look for Indian cities, states, or "India"
   - Consider company locations

3. LEAD QUALITY SCORING (0-100):
   - Profile completeness (20 points)
   - CEO/Leadership role (30 points)
   - India connection (20 points)
   - Company size/relevance (15 points)
   - Contact information availability (15 points)

4. DATA QUALITY ASSESSMENT:
   - How complete is the profile?
   - How reliable is the information?
   - What information is missing?

RESPOND IN THIS EXACT JSON FORMAT:
{
  "is_ceo": boolean,
  "confidence_score": float (0-1),
  "ceo_evidence": ["evidence1", "evidence2"],
  "company_info": {
    "name": "company name",
    "industry": "industry",
    "size": "estimated size",
    "location": "location"
  },
  "location_verified": boolean,
  "lead_score": float (0-100),
  "analysis_summary": "brief summary",
  "recommendations": ["recommendation1", "recommendation2"],
  "data_quality_score": float (0-1),
  "contact_likelihood": float (0-1)
}
"""
        
        return prompt
    
    async def _get_ai_analysis(self, prompt: str) -> str:
        """Get analysis from AI provider with retry logic"""
        
        for attempt in range(self.max_retries):
            try:
                if self.preferred_provider == AIProvider.OPENAI and self.openai_client:
                    return await self._get_openai_analysis(prompt)
                elif self.preferred_provider == AIProvider.CLAUDE and self.claude_client:
                    return await self._get_claude_analysis(prompt)
                else:
                    raise Exception("No AI provider available")
                    
            except Exception as e:
                logger.warning(f"AI analysis attempt {attempt + 1} failed: {e}")
                if attempt == self.max_retries - 1:
                    raise
                await asyncio.sleep(self.retry_delay * (attempt + 1))
        
        raise Exception("AI analysis failed after all retries")
    
    async def _get_openai_analysis(self, prompt: str) -> str:
        """Get analysis from OpenAI"""
        try:
            response = await asyncio.to_thread(
                self.openai_client.ChatCompletion.create,
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are an expert LinkedIn profile analyst specializing in CEO identification and lead qualification for the Indian market."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1000,
                temperature=0.1
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"OpenAI analysis failed: {e}")
            raise
    
    async def _get_claude_analysis(self, prompt: str) -> str:
        """Get analysis from Claude"""
        try:
            response = await asyncio.to_thread(
                self.claude_client.messages.create,
                model="claude-3-sonnet-20240229",
                max_tokens=1000,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            return response.content[0].text
            
        except Exception as e:
            logger.error(f"Claude analysis failed: {e}")
            raise

    def _parse_ai_response(self, ai_response: str, profile_data: Dict[str, Any]) -> ProfileAnalysis:
        """Parse AI response and create structured analysis"""
        try:
            # Extract JSON from response
            json_match = re.search(r'\{.*\}', ai_response, re.DOTALL)
            if not json_match:
                raise ValueError("No JSON found in AI response")

            analysis_data = json.loads(json_match.group())

            # Validate and create ProfileAnalysis
            return ProfileAnalysis(
                is_ceo=bool(analysis_data.get('is_ceo', False)),
                confidence_score=float(analysis_data.get('confidence_score', 0.0)),
                ceo_evidence=analysis_data.get('ceo_evidence', []),
                company_info=analysis_data.get('company_info', {}),
                location_verified=bool(analysis_data.get('location_verified', False)),
                lead_score=float(analysis_data.get('lead_score', 0.0)),
                analysis_summary=analysis_data.get('analysis_summary', ''),
                recommendations=analysis_data.get('recommendations', []),
                data_quality_score=float(analysis_data.get('data_quality_score', 0.0)),
                contact_likelihood=float(analysis_data.get('contact_likelihood', 0.0))
            )

        except Exception as e:
            logger.error(f"Failed to parse AI response: {e}")
            return self._create_fallback_analysis(profile_data)

    def _create_fallback_analysis(self, profile_data: Dict[str, Any]) -> ProfileAnalysis:
        """Create fallback analysis when AI fails"""
        try:
            # Basic rule-based analysis
            name = profile_data.get('name', '')
            headline = profile_data.get('headline', '').lower()
            location = profile_data.get('location', '').lower()
            company = profile_data.get('company', '').lower()

            # CEO detection
            is_ceo = any(keyword in headline for keyword in self.ceo_keywords)
            confidence_score = 0.7 if is_ceo else 0.3

            # India detection
            location_verified = any(keyword in location for keyword in self.india_keywords)

            # Basic lead scoring
            lead_score = 0.0
            if name: lead_score += 20
            if headline: lead_score += 20
            if is_ceo: lead_score += 30
            if location_verified: lead_score += 20
            if company: lead_score += 10

            return ProfileAnalysis(
                is_ceo=is_ceo,
                confidence_score=confidence_score,
                ceo_evidence=[headline] if is_ceo else [],
                company_info={"name": company, "industry": "Unknown", "size": "Unknown", "location": location},
                location_verified=location_verified,
                lead_score=lead_score,
                analysis_summary=f"Fallback analysis for {name}",
                recommendations=["Verify CEO status manually", "Confirm India location"],
                data_quality_score=0.5,
                contact_likelihood=0.4
            )

        except Exception as e:
            logger.error(f"Fallback analysis failed: {e}")
            return ProfileAnalysis(
                is_ceo=False,
                confidence_score=0.0,
                ceo_evidence=[],
                company_info={},
                location_verified=False,
                lead_score=0.0,
                analysis_summary="Analysis failed",
                recommendations=[],
                data_quality_score=0.0,
                contact_likelihood=0.0
            )

    async def batch_analyze_profiles(self, profiles: List[Dict[str, Any]]) -> List[ProfileAnalysis]:
        """Analyze multiple profiles in batch with rate limiting"""
        try:
            logger.info(f"Starting batch analysis of {len(profiles)} profiles")

            analyses = []
            for i, profile in enumerate(profiles):
                try:
                    logger.info(f"Analyzing profile {i+1}/{len(profiles)}: {profile.get('name', 'Unknown')}")

                    analysis = await self.analyze_profile(profile)
                    analyses.append(analysis)

                    # Rate limiting between requests
                    if i < len(profiles) - 1:  # Don't delay after last profile
                        await asyncio.sleep(1)  # 1 second between AI requests

                except Exception as e:
                    logger.error(f"Failed to analyze profile {i+1}: {e}")
                    analyses.append(self._create_fallback_analysis(profile))

            logger.info(f"Batch analysis completed: {len(analyses)} profiles analyzed")
            return analyses

        except Exception as e:
            logger.error(f"Batch analysis failed: {e}")
            return []

    async def filter_ceo_profiles(self, profiles: List[Dict[str, Any]], min_confidence: float = 0.7) -> List[Tuple[Dict[str, Any], ProfileAnalysis]]:
        """Filter profiles to find high-confidence CEOs"""
        try:
            logger.info(f"Filtering {len(profiles)} profiles for CEOs (min confidence: {min_confidence})")

            ceo_profiles = []
            analyses = await self.batch_analyze_profiles(profiles)

            for profile, analysis in zip(profiles, analyses):
                if analysis.is_ceo and analysis.confidence_score >= min_confidence:
                    ceo_profiles.append((profile, analysis))

            logger.info(f"Found {len(ceo_profiles)} high-confidence CEO profiles")
            return ceo_profiles

        except Exception as e:
            logger.error(f"CEO filtering failed: {e}")
            return []

    def get_analysis_summary(self, analyses: List[ProfileAnalysis]) -> Dict[str, Any]:
        """Generate summary statistics from analyses"""
        try:
            if not analyses:
                return {}

            total_profiles = len(analyses)
            ceo_count = sum(1 for a in analyses if a.is_ceo)
            india_count = sum(1 for a in analyses if a.location_verified)
            avg_lead_score = sum(a.lead_score for a in analyses) / total_profiles
            avg_confidence = sum(a.confidence_score for a in analyses) / total_profiles
            avg_data_quality = sum(a.data_quality_score for a in analyses) / total_profiles

            return {
                "total_profiles": total_profiles,
                "ceo_count": ceo_count,
                "ceo_percentage": (ceo_count / total_profiles) * 100,
                "india_count": india_count,
                "india_percentage": (india_count / total_profiles) * 100,
                "average_lead_score": round(avg_lead_score, 2),
                "average_confidence": round(avg_confidence, 2),
                "average_data_quality": round(avg_data_quality, 2),
                "high_quality_leads": sum(1 for a in analyses if a.lead_score >= 70),
                "analysis_timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
            }

        except Exception as e:
            logger.error(f"Summary generation failed: {e}")
            return {}
