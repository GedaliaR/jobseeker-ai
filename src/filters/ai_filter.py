"""
AI-powered job relevance filter using OpenAI.
Analyzes job descriptions against user's resume for relevance scoring.
"""

from typing import List, Dict, Any, Optional
import os
from openai import OpenAI
from ..utils.logger import get_logger

logger = get_logger()


class AIFilter:
    """
    AI-powered filter using OpenAI to assess job relevance.
    
    Compares job descriptions with user's resume/skills to provide
    intelligent relevance scoring.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None, resume_text: Optional[str] = None):
        """
        Initialize AI filter.
        
        Args:
            config: Configuration dictionary
            resume_text: Optional resume text (if not using file)
        """
        if not config:
            raise ValueError("Configuration is required for AIFilter")
        
        # Get OpenAI settings
        openai_config = config.get('openai', {})
        self.api_key = openai_config.get('api_key')
        self.model = openai_config.get('model', 'gpt-4o-mini')
        self.enabled = openai_config.get('enabled', True)
        
        if not self.enabled:
            logger.warning("AI filter is disabled in configuration")
            return
        
        if not self.api_key or self.api_key == 'YOUR_API_KEY_HERE':
            logger.warning("No valid OpenAI API key configured. AI filter will be disabled.")
            self.enabled = False
            return
        
        # Initialize OpenAI client
        # Note: Using custom httpx client to handle SSL certificate issues in some environments
        import httpx
        http_client = httpx.Client(verify=False)  # Disable SSL verification
        self.client = OpenAI(api_key=self.api_key, http_client=http_client)
        
        # Suppress SSL warnings
        import warnings
        warnings.filterwarnings('ignore', message='Unverified HTTPS request')
        
        # Load resume
        if resume_text:
            self.resume_text = resume_text
        else:
            self.resume_text = self._load_resume(config)
        
        # Filter settings - stricter threshold for better quality
        self.min_relevance_score = 0.75  # Minimum score to pass filter (increased from 0.6)
        self.max_tokens = 500  # Max tokens for AI response
        
        logger.info(f"AIFilter initialized with model: {self.model}")
    
    def _load_resume(self, config: Dict[str, Any]) -> str:
        """
        Load resume from file.
        
        Args:
            config: Configuration dictionary
            
        Returns:
            Resume text
        """
        resume_path = config.get('user', {}).get('base_resume_path')
        
        if not resume_path:
            logger.warning("No resume path configured")
            return ""
        
        try:
            # For now, we'll create a simple text summary from config
            # In the future, this should parse DOCX/PDF files
            user_info = config.get('user', {})
            preferences = config.get('preferences', {})
            
            resume_text = f"""
Resume Summary:
Name: {user_info.get('name', 'N/A')}
Email: {user_info.get('email', 'N/A')}
Experience: {preferences.get('experience_years', 0)} years
Skills: {', '.join(preferences.get('keywords', []))}
Location Preference: {preferences.get('location', 'N/A')}
Job Types: {', '.join(preferences.get('job_types', []))}
"""
            return resume_text.strip()
            
        except Exception as e:
            logger.error(f"Error loading resume: {e}")
            return ""
    
    def filter_jobs(self, jobs: List[Any]) -> List[Any]:
        """
        Filter jobs using AI relevance scoring.
        
        Args:
            jobs: List of Job objects or job dictionaries
            
        Returns:
            List of jobs with relevance scores (maintains same type as input)
        """
        if not self.enabled:
            logger.warning("AI filter is disabled, returning all jobs")
            return jobs
        
        relevant_jobs = []
        
        for i, job in enumerate(jobs, 1):
            try:
                # Handle both Job objects and dictionaries
                title = job.title if hasattr(job, 'title') else job.get('title', 'Unknown')
                logger.info(f"AI analyzing job {i}/{len(jobs)}: {title}")
                
                score = self.score_job(job)
                
                # Set relevance score based on object type
                if hasattr(job, 'relevance_score'):
                    job.relevance_score = score
                else:
                    job['relevance_score'] = score
                
                if score >= self.min_relevance_score:
                    relevant_jobs.append(job)
                    logger.info(f"  ✓ Relevant (score: {score:.2f})")
                else:
                    logger.info(f"  ✗ Not relevant (score: {score:.2f})")
                    
            except Exception as e:
                logger.error(f"Error scoring job: {e}")
                # If AI fails, include the job with neutral score
                if hasattr(job, 'relevance_score'):
                    job.relevance_score = 0.5
                else:
                    job['relevance_score'] = 0.5
                relevant_jobs.append(job)
        
        logger.info(f"AI filter: {len(relevant_jobs)}/{len(jobs)} jobs passed")
        return relevant_jobs
    
    def score_job(self, job: Any) -> float:
        """
        Score a single job's relevance using AI.
        
        Args:
            job: Job object or job dictionary
            
        Returns:
            Relevance score between 0.0 and 1.0
        """
        if not self.enabled:
            return 0.5  # Neutral score if AI is disabled
        
        # Build prompt
        prompt = self._build_scoring_prompt(job)
        
        try:
            # Call OpenAI API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a career advisor analyzing job opportunities."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=self.max_tokens,
                temperature=0.3  # Lower temperature for more consistent scoring
            )
            
            # Parse response
            result = response.choices[0].message.content.strip()
            score = self._parse_score(result)
            
            return score
            
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            return 0.5  # Return neutral score on error
    
    def _build_scoring_prompt(self, job: Any) -> str:
        """
        Build the AI prompt for job scoring.
        
        Args:
            job: Job object or job dictionary
            
        Returns:
            Prompt string
        """
        # Extract fields handling both Job objects and dictionaries
        if hasattr(job, 'title'):
            title = job.title
            company = job.company
            location = job.location
            description = job.description or ''
            skills = job.skills if job.skills else []
        else:
            title = job.get('title', 'N/A')
            company = job.get('company', 'N/A')
            location = job.get('location', 'N/A')
            description = job.get('description', '')
            skills = job.get('skills', [])
        
        prompt = f"""
I need you to analyze how well this job matches my background and skills with a FOCUS ON TECHNICAL ALIGNMENT.

MY RESUME:
{self.resume_text}

JOB POSTING:
Title: {title}
Company: {company}
Location: {location}
Description: {description[:1500]}  # Limit description length
Skills Required: {', '.join(skills[:15]) if skills else 'Not specified'}

ANALYSIS REQUEST:
Provide a relevance score from 0.0 to 1.0 indicating how well this job matches my background.

CRITICAL SCORING CRITERIA (in priority order):
1. **Technical Skills Match (60% weight)**: Do I have the ACTUAL technical skills, programming languages, frameworks, and tools they require? Be STRICT - if they need Python and I don't have it, that's a major penalty.
2. **Experience Level Match (25% weight)**: Does my years of experience and seniority level match what they're looking for? Don't recommend senior roles for junior experience or vice versa.
3. **Domain/Industry Experience (10% weight)**: Do I have relevant domain knowledge or similar project experience?
4. **Role Type Alignment (5% weight)**: Does the role type (backend, frontend, full-stack, etc.) match my background?

IGNORE soft skills and cultural fit - focus ONLY on hard technical requirements and actual experience.

Be CONSERVATIVE in scoring - only give 0.8+ if there's a very strong technical match. Give 0.6 or below if there are significant technical skill gaps.

Respond with ONLY a number between 0.0 and 1.0, followed by a brief one-sentence explanation focusing on technical fit.
Format: "SCORE: 0.85 - Brief explanation here"
"""
        return prompt.strip()
    
    def _parse_score(self, response: str) -> float:
        """
        Parse the AI response to extract the score.
        
        Args:
            response: AI response text
            
        Returns:
            Score between 0.0 and 1.0
        """
        try:
            # Look for "SCORE: X.XX" pattern
            import re
            match = re.search(r'SCORE:\s*([0-9]*\.?[0-9]+)', response, re.IGNORECASE)
            if match:
                score = float(match.group(1))
                # Ensure score is between 0 and 1
                return max(0.0, min(1.0, score))
            
            # Fallback: try to find any number between 0 and 1
            match = re.search(r'\b0?\.[0-9]+\b', response)
            if match:
                score = float(match.group(0))
                return max(0.0, min(1.0, score))
            
            # If no score found, try to find percentage and convert
            match = re.search(r'(\d+)%', response)
            if match:
                score = int(match.group(1)) / 100.0
                return max(0.0, min(1.0, score))
            
            logger.warning(f"Could not parse score from response: {response[:100]}")
            return 0.5  # Default neutral score
            
        except Exception as e:
            logger.error(f"Error parsing score: {e}")
            return 0.5
    
    def get_detailed_analysis(self, job: Dict[str, Any]) -> str:
        """
        Get detailed AI analysis of a job (not just a score).
        
        Args:
            job: Job dictionary
            
        Returns:
            Detailed analysis text
        """
        if not self.enabled:
            return "AI analysis is disabled"
        
        prompt = f"""
Analyze this job opportunity against my background:

MY RESUME:
{self.resume_text}

JOB:
{job.get('title')} at {job.get('company')}
{job.get('description', '')[:1000]}

Provide a detailed analysis covering:
1. Skills match and gaps
2. Why this is/isn't a good fit
3. What I should highlight in my application
4. Any concerns or red flags

Keep the analysis concise (3-4 sentences).
"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a career advisor."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=300,
                temperature=0.5
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Error getting detailed analysis: {e}")
            return f"Error: {str(e)}"