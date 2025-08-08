"""
Data Export Service for LinkedIn Profiles
Supports CSV, Excel, and JSON export formats with comprehensive data formatting
"""

import os
import csv
import json
import time
from typing import Dict, List, Any, Optional
from io import StringIO, BytesIO
import pandas as pd
from loguru import logger
from datetime import datetime


class ExportService:
    """Service for exporting LinkedIn profile data in various formats"""
    
    def __init__(self):
        self.export_dir = "exports"
        self.ensure_export_directory()
    
    def ensure_export_directory(self):
        """Ensure export directory exists"""
        if not os.path.exists(self.export_dir):
            os.makedirs(self.export_dir)
            logger.info(f"Created export directory: {self.export_dir}")
    
    def export_to_csv(self, profiles_data: List[Dict[str, Any]], filename: Optional[str] = None) -> str:
        """Export LinkedIn profiles to CSV format"""
        try:
            if not profiles_data:
                raise ValueError("No data to export")
            
            # Generate filename if not provided
            if not filename:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"linkedin_profiles_{timestamp}.csv"
            
            filepath = os.path.join(self.export_dir, filename)
            
            # Flatten the data for CSV export
            flattened_data = []
            for item in profiles_data:
                flattened_item = self._flatten_profile_data(item)
                flattened_data.append(flattened_item)
            
            # Get all possible columns
            all_columns = set()
            for item in flattened_data:
                all_columns.update(item.keys())
            
            # Sort columns for consistent output
            columns = sorted(list(all_columns))
            
            # Write CSV
            with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=columns)
                writer.writeheader()
                
                for item in flattened_data:
                    # Ensure all columns are present
                    row = {col: item.get(col, '') for col in columns}
                    writer.writerow(row)
            
            logger.info(f"Exported {len(profiles_data)} profiles to CSV: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"CSV export failed: {e}")
            raise
    
    def export_to_excel(self, profiles_data: List[Dict[str, Any]], filename: Optional[str] = None) -> str:
        """Export LinkedIn profiles to Excel format with multiple sheets"""
        try:
            if not profiles_data:
                raise ValueError("No data to export")
            
            # Generate filename if not provided
            if not filename:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"linkedin_profiles_{timestamp}.xlsx"
            
            filepath = os.path.join(self.export_dir, filename)
            
            # Create Excel writer
            with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                
                # Main profiles sheet
                profiles_df = self._create_profiles_dataframe(profiles_data)
                profiles_df.to_excel(writer, sheet_name='Profiles', index=False)
                
                # CEO Analysis sheet (if AI analysis is present)
                ceo_analysis_df = self._create_ceo_analysis_dataframe(profiles_data)
                if not ceo_analysis_df.empty:
                    ceo_analysis_df.to_excel(writer, sheet_name='CEO_Analysis', index=False)
                
                # Experience sheet
                experience_df = self._create_experience_dataframe(profiles_data)
                if not experience_df.empty:
                    experience_df.to_excel(writer, sheet_name='Experience', index=False)
                
                # Summary sheet
                summary_df = self._create_summary_dataframe(profiles_data)
                summary_df.to_excel(writer, sheet_name='Summary', index=False)
            
            logger.info(f"Exported {len(profiles_data)} profiles to Excel: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Excel export failed: {e}")
            raise
    
    def export_to_json(self, profiles_data: List[Dict[str, Any]], filename: Optional[str] = None) -> str:
        """Export LinkedIn profiles to JSON format"""
        try:
            if not profiles_data:
                raise ValueError("No data to export")
            
            # Generate filename if not provided
            if not filename:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"linkedin_profiles_{timestamp}.json"
            
            filepath = os.path.join(self.export_dir, filename)
            
            # Prepare export data
            export_data = {
                "export_info": {
                    "timestamp": datetime.now().isoformat(),
                    "total_profiles": len(profiles_data),
                    "export_format": "json"
                },
                "profiles": profiles_data
            }
            
            # Write JSON
            with open(filepath, 'w', encoding='utf-8') as jsonfile:
                json.dump(export_data, jsonfile, indent=2, ensure_ascii=False, default=str)
            
            logger.info(f"Exported {len(profiles_data)} profiles to JSON: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"JSON export failed: {e}")
            raise
    
    def _flatten_profile_data(self, profile_item: Dict[str, Any]) -> Dict[str, str]:
        """Flatten nested profile data for CSV export"""
        flattened = {}
        
        # Handle profile data
        profile = profile_item.get('profile', {})
        for key, value in profile.items():
            if isinstance(value, (list, dict)):
                flattened[f"profile_{key}"] = json.dumps(value) if value else ""
            else:
                flattened[f"profile_{key}"] = str(value) if value is not None else ""
        
        # Handle analysis data
        analysis = profile_item.get('analysis', {})
        for key, value in analysis.items():
            if isinstance(value, (list, dict)):
                flattened[f"analysis_{key}"] = json.dumps(value) if value else ""
            else:
                flattened[f"analysis_{key}"] = str(value) if value is not None else ""
        
        # Add metadata
        flattened['export_timestamp'] = datetime.now().isoformat()
        
        return flattened
    
    def _create_profiles_dataframe(self, profiles_data: List[Dict[str, Any]]) -> pd.DataFrame:
        """Create main profiles DataFrame"""
        profiles = []
        
        for item in profiles_data:
            profile = item.get('profile', {})
            analysis = item.get('analysis', {})
            
            profile_row = {
                'Name': profile.get('name', ''),
                'Headline': profile.get('headline', ''),
                'Location': profile.get('location', ''),
                'Company': profile.get('company', ''),
                'Profile_URL': profile.get('profile_url', ''),
                'Email': profile.get('email', ''),
                'Phone': profile.get('phone', ''),
                'Is_CEO': analysis.get('is_ceo', False),
                'CEO_Confidence': analysis.get('confidence_score', 0),
                'Lead_Score': analysis.get('lead_score', 0),
                'Data_Quality': analysis.get('data_quality_score', 0),
                'Contact_Likelihood': analysis.get('contact_likelihood', 0),
                'Location_Verified': analysis.get('location_verified', False),
                'Scraped_At': profile.get('scraped_at', ''),
            }
            
            profiles.append(profile_row)
        
        return pd.DataFrame(profiles)
    
    def _create_ceo_analysis_dataframe(self, profiles_data: List[Dict[str, Any]]) -> pd.DataFrame:
        """Create CEO analysis DataFrame"""
        ceo_data = []
        
        for item in profiles_data:
            profile = item.get('profile', {})
            analysis = item.get('analysis', {})
            
            if analysis.get('is_ceo'):
                ceo_row = {
                    'Name': profile.get('name', ''),
                    'Company': analysis.get('company_info', {}).get('name', ''),
                    'Industry': analysis.get('company_info', {}).get('industry', ''),
                    'Company_Size': analysis.get('company_info', {}).get('size', ''),
                    'CEO_Evidence': '; '.join(analysis.get('ceo_evidence', [])),
                    'Confidence_Score': analysis.get('confidence_score', 0),
                    'Lead_Score': analysis.get('lead_score', 0),
                    'Analysis_Summary': analysis.get('analysis_summary', ''),
                    'Recommendations': '; '.join(analysis.get('recommendations', []))
                }
                ceo_data.append(ceo_row)
        
        return pd.DataFrame(ceo_data)
    
    def _create_experience_dataframe(self, profiles_data: List[Dict[str, Any]]) -> pd.DataFrame:
        """Create experience DataFrame"""
        experience_data = []
        
        for item in profiles_data:
            profile = item.get('profile', {})
            name = profile.get('name', '')
            
            for exp in profile.get('experience', []):
                exp_row = {
                    'Name': name,
                    'Job_Title': exp.get('title', ''),
                    'Company': exp.get('company', ''),
                    'Duration': exp.get('duration', ''),
                    'Location': exp.get('location', ''),
                    'Description': exp.get('description', ''),
                    'Position_Order': exp.get('position', 0)
                }
                experience_data.append(exp_row)
        
        return pd.DataFrame(experience_data)
    
    def _create_summary_dataframe(self, profiles_data: List[Dict[str, Any]]) -> pd.DataFrame:
        """Create summary statistics DataFrame"""
        total_profiles = len(profiles_data)
        ceo_count = sum(1 for item in profiles_data if item.get('analysis', {}).get('is_ceo', False))
        india_count = sum(1 for item in profiles_data if item.get('analysis', {}).get('location_verified', False))
        
        # Calculate averages
        lead_scores = [item.get('analysis', {}).get('lead_score', 0) for item in profiles_data]
        avg_lead_score = sum(lead_scores) / len(lead_scores) if lead_scores else 0
        
        confidence_scores = [item.get('analysis', {}).get('confidence_score', 0) for item in profiles_data]
        avg_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0
        
        summary_data = [
            {'Metric': 'Total Profiles', 'Value': total_profiles},
            {'Metric': 'CEO Count', 'Value': ceo_count},
            {'Metric': 'CEO Percentage', 'Value': f"{(ceo_count/total_profiles)*100:.1f}%" if total_profiles > 0 else "0%"},
            {'Metric': 'India Verified Count', 'Value': india_count},
            {'Metric': 'India Percentage', 'Value': f"{(india_count/total_profiles)*100:.1f}%" if total_profiles > 0 else "0%"},
            {'Metric': 'Average Lead Score', 'Value': f"{avg_lead_score:.2f}"},
            {'Metric': 'Average Confidence', 'Value': f"{avg_confidence:.2f}"},
            {'Metric': 'Export Timestamp', 'Value': datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
        ]
        
        return pd.DataFrame(summary_data)
    
    def get_export_formats(self) -> List[str]:
        """Get list of supported export formats"""
        return ['csv', 'excel', 'json']
    
    def cleanup_old_exports(self, days_old: int = 7):
        """Clean up export files older than specified days"""
        try:
            current_time = time.time()
            cutoff_time = current_time - (days_old * 24 * 60 * 60)
            
            removed_count = 0
            for filename in os.listdir(self.export_dir):
                filepath = os.path.join(self.export_dir, filename)
                if os.path.isfile(filepath):
                    file_time = os.path.getmtime(filepath)
                    if file_time < cutoff_time:
                        os.remove(filepath)
                        removed_count += 1
            
            logger.info(f"Cleaned up {removed_count} old export files")
            
        except Exception as e:
            logger.error(f"Export cleanup failed: {e}")
