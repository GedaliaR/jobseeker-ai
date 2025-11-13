"""
Keyword-based job filter.
Filters jobs based on required and excluded keywords.
"""

from typing import List, Dict, Any, Optional
import re
from ..utils.logger import get_logger

logger = get_logger()


class KeywordFilter:
    """
    Filter jobs based on keyword matching.
    
    Checks job titles and descriptions for required keywords
    and excludes jobs with unwanted keywords.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize keyword filter.
        
        Args:
            config: Configuration dictionary
        """
        if config:
            preferences = config.get('preferences', {})
            self.required_keywords = [kw.lower() for kw in preferences.get('keywords', [])]
            self.excluded_keywords = [kw.lower() for kw in preferences.get('excluded_keywords', [])]
            self.min_keyword_matches = preferences.get('min_keyword_matches', 1)
        else:
            self.required_keywords = []
            self.excluded_keywords = []
            self.min_keyword_matches = 1
        
        logger.info(f"KeywordFilter initialized with {len(self.required_keywords)} required keywords, "
                   f"{len(self.excluded_keywords)} excluded keywords")
    
    def filter_jobs(self, jobs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Filter a list of jobs based on keywords.
        
        Args:
            jobs: List of job dictionaries
            
        Returns:
            List of filtered jobs with keyword match counts
        """
        filtered_jobs = []
        
        for job in jobs:
            match_count, matched_keywords = self._count_keyword_matches(job)
            
            # Get title for logging (handle both dict and Job object)
            title = job.get('title') if hasattr(job, 'get') else getattr(job, 'title', 'Unknown')
            
            # Check if job meets minimum keyword requirement
            if match_count >= self.min_keyword_matches:
                # Check for excluded keywords
                if not self._has_excluded_keywords(job):
                    # Add metadata (handle both dict and Job object)
                    if hasattr(job, 'get'):
                        job['keyword_match_count'] = match_count
                        job['matched_keywords'] = matched_keywords
                    else:
                        job.keyword_match_count = match_count
                        # matched_keywords is not a field in Job model, skip it
                    filtered_jobs.append(job)
                else:
                    logger.debug(f"Excluded job: {title} - contains excluded keywords")
            else:
                logger.debug(f"Filtered out: {title} - only {match_count} keyword matches")
        
        logger.info(f"Keyword filter: {len(filtered_jobs)}/{len(jobs)} jobs passed")
        return filtered_jobs
    
    def _count_keyword_matches(self, job: Dict[str, Any]) -> tuple[int, List[str]]:
        """
        Count how many required keywords appear in the job.
        Now requires keywords to match in BOTH title/skills AND description to be stricter.
        
        Args:
            job: Job dictionary or Job object
            
        Returns:
            Tuple of (match_count, matched_keywords)
        """
        # Handle both dict and Job object
        if hasattr(job, 'get'):
            # It's a dict
            title = job.get('title', '')
            description = job.get('description', '')
            skills = job.get('skills', [])
        else:
            # It's a Job object
            title = getattr(job, 'title', '')
            description = getattr(job, 'description', '')
            skills_str = getattr(job, 'skills', '')
            # Parse JSON string if needed
            if isinstance(skills_str, str):
                try:
                    import json
                    skills = json.loads(skills_str) if skills_str else []
                except:
                    skills = []
            else:
                skills = skills_str or []
        
        # Prepare text for searching
        if isinstance(skills, list):
            skills_text = ' '.join(skills)
        else:
            skills_text = str(skills)
        
        # Create separate searchable texts for stricter matching
        title_skills_text = f"{title} {skills_text}".lower()
        description_text = description.lower() if description else ""
        
        matched_keywords = []
        for keyword in self.required_keywords:
            # Use word boundaries to avoid partial matches
            pattern = r'\b' + re.escape(keyword) + r'\b'
            
            # Keyword must appear in BOTH title/skills AND description to count
            in_title_or_skills = re.search(pattern, title_skills_text, re.IGNORECASE)
            in_description = re.search(pattern, description_text, re.IGNORECASE)
            
            # Only count if found in both areas (stricter filtering)
            if in_title_or_skills and in_description:
                matched_keywords.append(keyword)
        
        return len(matched_keywords), matched_keywords
    
    def _has_excluded_keywords(self, job: Dict[str, Any]) -> bool:
        """
        Check if job contains any excluded keywords.
        
        Args:
            job: Job dictionary or Job object
            
        Returns:
            True if job has excluded keywords, False otherwise
        """
        # Handle both dict and Job object
        if hasattr(job, 'get'):
            # It's a dict
            title = job.get('title', '')
            description = job.get('description', '')
        else:
            # It's a Job object
            title = getattr(job, 'title', '')
            description = getattr(job, 'description', '')
        
        # Combine title and description
        text_parts = [title, description]
        search_text = ' '.join(text_parts).lower()
        
        for keyword in self.excluded_keywords:
            pattern = r'\b' + re.escape(keyword) + r'\b'
            if re.search(pattern, search_text, re.IGNORECASE):
                logger.debug(f"Found excluded keyword: {keyword}")
                return True
        
        return False
    
    def score_job(self, job: Dict[str, Any]) -> float:
        """
        Calculate a relevance score (0.0 to 1.0) based on keyword matches.
        
        Args:
            job: Job dictionary
            
        Returns:
            Score between 0.0 and 1.0
        """
        if not self.required_keywords:
            return 1.0
        
        match_count, _ = self._count_keyword_matches(job)
        
        # Check for excluded keywords
        if self._has_excluded_keywords(job):
            return 0.0
        
        # Calculate score as percentage of keywords matched
        score = min(match_count / len(self.required_keywords), 1.0)
        
        return score
    
    def is_relevant(self, job: Dict[str, Any]) -> bool:
        """
        Check if a single job is relevant based on keywords.
        
        Args:
            job: Job dictionary
            
        Returns:
            True if job passes filter, False otherwise
        """
        match_count, _ = self._count_keyword_matches(job)
        
        if match_count < self.min_keyword_matches:
            return False
        
        if self._has_excluded_keywords(job):
            return False
        
        return True
    
    def get_statistics(self, jobs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Get statistics about keyword matches across jobs.
        
        Args:
            jobs: List of job dictionaries
            
        Returns:
            Dictionary with statistics
        """
        if not jobs:
            return {
                'total_jobs': 0,
                'passed': 0,
                'failed': 0,
                'avg_matches': 0,
                'keyword_frequency': {}
            }
        
        passed = 0
        failed = 0
        total_matches = 0
        keyword_frequency = {kw: 0 for kw in self.required_keywords}
        
        for job in jobs:
            if self.is_relevant(job):
                passed += 1
                match_count, matched_keywords = self._count_keyword_matches(job)
                total_matches += match_count
                
                for keyword in matched_keywords:
                    keyword_frequency[keyword] += 1
            else:
                failed += 1
        
        return {
            'total_jobs': len(jobs),
            'passed': passed,
            'failed': failed,
            'pass_rate': passed / len(jobs) if jobs else 0,
            'avg_matches': total_matches / passed if passed > 0 else 0,
            'keyword_frequency': keyword_frequency
        }