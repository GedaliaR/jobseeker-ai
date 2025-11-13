#!/usr/bin/env python3
"""
JobSeeker AI - Main Orchestrator

This is the main entry point for the JobSeeker AI application.
It coordinates all components to scrape jobs, filter them, and generate tailored resumes.

Usage:
    python main.py scrape --source remoteok --limit 50
    python main.py filter --threshold 0.6
    python main.py generate-resumes --min-score 0.6
    python main.py full-run --source remoteok --limit 20
    python main.py stats
    python main.py list-jobs --filter relevant
"""

import argparse
import sys
from datetime import datetime
from typing import List, Dict, Optional

from src.scrapers.remoteok_scraper import RemoteOKScraper
from src.scrapers.indeed_scraper import IndeedScraper
from src.scrapers.linkedin_scraper import LinkedInScraper
from src.scrapers.wellfound_scraper import WellfoundScraper
from src.filters.keyword_filter import KeywordFilter
from src.filters.ai_filter import AIFilter
from src.resume_builder.resume_generator import ResumeGenerator
from src.db.database import Database
from src.db.models import Job
from src.utils.config import load_config
from src.utils.logger import setup_logger, get_logger

logger = get_logger(__name__)


class JobSeekerAI:
    """Main orchestrator for the JobSeeker AI application."""
    
    def __init__(self, config_path: str = "config.yaml"):
        """
        Initialize the JobSeeker AI orchestrator.
        
        Args:
            config_path: Path to configuration file
        """
        logger.info("Initializing JobSeeker AI...")
        
        # Load configuration
        self.config = load_config(config_path)
        
        # Initialize database
        self.db = Database(self.config)
        
        # Initialize components
        self.scrapers = self._initialize_scrapers()
        self.keyword_filter = KeywordFilter(self.config)
        self.ai_filter = AIFilter(self.config)
        
        # Get base resume path from config
        base_resume_path = self.config.get('user', {}).get('base_resume_path', './data/base_resume.docx')
        self.resume_generator = ResumeGenerator(base_resume_path)
        
        logger.info("JobSeeker AI initialized successfully")
    
    def _initialize_scrapers(self) -> Dict[str, object]:
        """Initialize available scrapers."""
        return {
            "remoteok": RemoteOKScraper(self.config),
            "indeed": IndeedScraper(self.config),
            "linkedin": LinkedInScraper(self.config),
            "wellfound": WellfoundScraper(self.config)
        }
    
    def scrape_jobs(
        self,
        source: str = "remoteok",
        limit: Optional[int] = None,
        save_to_db: bool = True
    ) -> List[Job]:
        """
        Scrape jobs from specified source.
        
        Args:
            source: Job board to scrape from
            limit: Maximum number of jobs to scrape
            save_to_db: Whether to save jobs to database
        
        Returns:
            List of scraped Job objects
        """
        logger.info(f"{'='*60}")
        logger.info(f"SCRAPING JOBS FROM {source.upper()}")
        logger.info(f"{'='*60}")
        
        # Get scraper
        scraper = self.scrapers.get(source.lower())
        if not scraper:
            available = ", ".join(self.scrapers.keys())
            raise ValueError(f"Unknown source: {source}. Available: {available}")
        
        # Get queries from config
        queries = self.config.get("scraping", {}).get("search_queries", ["Software Developer"])
        locations = self.config.get("scraping", {}).get("locations", ["Remote"])
        max_jobs = limit or self.config.get("scraping", {}).get("max_jobs_per_source", 50)
        
        # Update scraper's max_jobs if limit provided
        if limit:
            scraper.max_jobs = limit
        
        # Scrape jobs
        all_jobs = []
        for query in queries:
            for location in locations:
                logger.info(f"Scraping for: '{query}' in '{location}'")
                jobs = scraper.scrape_jobs(query=query, location=location)
                all_jobs.extend(jobs)
                logger.info(f"  Found {len(jobs)} jobs")
        
        # Deduplicate by URL
        seen_urls = set()
        unique_jobs = []
        for job in all_jobs:
            url = job.get('url', '')
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_jobs.append(job)
        
        logger.info(f"\nTotal unique jobs scraped: {len(unique_jobs)}")
        
        # Save to database
        if save_to_db and unique_jobs:
            logger.info("Saving jobs to database...")
            added, updated, skipped = self.db.bulk_add_jobs(unique_jobs)
            logger.info(f"  Added: {added}, Updated: {updated}, Skipped: {skipped}")
        
        return unique_jobs
    
    def filter_jobs(
        self,
        jobs: Optional[List[Job]] = None,
        use_keyword: bool = True,
        use_ai: bool = True,
        ai_threshold: float = 0.6,
        update_db: bool = True
    ) -> List[Job]:
        """
        Filter jobs using keyword and/or AI filters.
        
        Args:
            jobs: List of jobs to filter (if None, loads from DB)
            use_keyword: Apply keyword filter
            use_ai: Apply AI filter
            ai_threshold: Minimum relevance score for AI filter
            update_db: Update database with scores
        
        Returns:
            List of filtered Job objects
        """
        logger.info(f"{'='*60}")
        logger.info(f"FILTERING JOBS")
        logger.info(f"{'='*60}")
        
        # Load jobs from database if not provided
        if jobs is None:
            logger.info("Loading jobs from database...")
            jobs = self.db.get_all_jobs()
            logger.info(f"Loaded {len(jobs)} jobs")
        
        if not jobs:
            logger.warning("No jobs to filter")
            return []
        
        filtered_jobs = jobs
        
        # Apply keyword filter
        if use_keyword:
            logger.info("\nApplying keyword filter...")
            filtered_jobs = self.keyword_filter.filter_jobs(filtered_jobs)
            logger.info(f"  Passed keyword filter: {len(filtered_jobs)}/{len(jobs)} jobs")
            
            # Update database with keyword scores
            if update_db:
                for job in filtered_jobs:
                    if job.keyword_match_count is not None:
                        self.db.update_job(job.job_hash, {
                            "keyword_match_count": job.keyword_match_count
                        })
        
        # Apply AI filter
        if use_ai and filtered_jobs:
            logger.info("\nApplying AI filter...")
            logger.info(f"Relevance threshold: {ai_threshold}")
            
            # AI filter scores all jobs and returns them (doesn't filter by threshold)
            filtered_jobs = self.ai_filter.filter_jobs(filtered_jobs)
            
            # Filter by threshold after scoring
            filtered_jobs = [job for job in filtered_jobs 
                           if job.relevance_score and job.relevance_score >= ai_threshold]
            
            logger.info(f"  Passed AI filter: {len(filtered_jobs)}/{len(jobs)} jobs")
            
            # Update database with AI scores
            if update_db:
                for job in jobs:
                    if job.relevance_score is not None:
                        self.db.update_job(job.job_hash, {
                            "relevance_score": job.relevance_score
                        })
        
        logger.info(f"\n✓ Final filtered jobs: {len(filtered_jobs)}")
        return filtered_jobs
    
    def generate_resumes(
        self,
        jobs: Optional[List[Job]] = None,
        min_score: float = 0.6,
        max_resumes: Optional[int] = None,
        output_dir: str = "data/resumes",
        update_db: bool = True
    ) -> Dict[str, str]:
        """
        Generate tailored resumes for filtered jobs.
        
        Args:
            jobs: List of jobs (if None, loads high-scoring jobs from DB)
            min_score: Minimum relevance score
            max_resumes: Maximum number of resumes to generate
            output_dir: Directory to save resumes
            update_db: Update database with resume paths
        
        Returns:
            Dictionary mapping job hashes to resume file paths
        """
        logger.info(f"{'='*60}")
        logger.info(f"GENERATING RESUMES")
        logger.info(f"{'='*60}")
        
        # Load jobs from database if not provided
        if jobs is None:
            logger.info(f"Loading jobs with relevance_score >= {min_score}...")
            jobs = self.db.search_jobs(min_relevance=min_score)
            logger.info(f"Found {len(jobs)} qualifying jobs")
        
        if not jobs:
            logger.warning("No jobs to generate resumes for")
            return {}
        
        # Limit number of resumes if specified
        if max_resumes and len(jobs) > max_resumes:
            logger.info(f"Limiting to {max_resumes} resumes")
            jobs = jobs[:max_resumes]
        
        # Generate resumes
        logger.info(f"\nGenerating {len(jobs)} tailored resumes...")
        results = self.resume_generator.generate_batch(jobs, output_dir)
        
        # Update database with resume paths
        if update_db:
            logger.info("\nUpdating database with resume paths...")
            for job_hash, resume_path in results.items():
                self.db.update_resume_path(job_hash, resume_path)
        
        # Show statistics
        stats = self.resume_generator.get_statistics()
        logger.info(f"\n✓ Resume generation complete!")
        logger.info(f"  Resumes created: {stats['resumes_generated']}")
        logger.info(f"  Total cost: ${stats['total_cost']:.4f}")
        logger.info(f"  Avg cost per resume: ${stats['avg_cost_per_resume']:.4f}")
        
        return results
    
    def full_run(
        self,
        source: str = "remoteok",
        scrape_limit: Optional[int] = None,
        ai_threshold: float = 0.6,
        max_resumes: Optional[int] = None
    ) -> Dict[str, any]:
        """
        Execute the full pipeline: scrape → filter → generate resumes.
        
        Args:
            source: Job board to scrape from
            scrape_limit: Maximum jobs to scrape
            ai_threshold: Minimum AI relevance score
            max_resumes: Maximum resumes to generate
        
        Returns:
            Dictionary with results summary
        """
        logger.info(f"\n{'='*60}")
        logger.info(f"FULL PIPELINE EXECUTION")
        logger.info(f"{'='*60}")
        logger.info(f"Source: {source}")
        logger.info(f"AI Threshold: {ai_threshold}")
        logger.info(f"Max Resumes: {max_resumes or 'unlimited'}")
        logger.info(f"{'='*60}\n")
        
        start_time = datetime.now()
        
        # Step 1: Scrape
        scraped_jobs = self.scrape_jobs(source=source, limit=scrape_limit, save_to_db=True)
        
        if not scraped_jobs:
            logger.warning("No jobs scraped - aborting pipeline")
            return {
                "jobs_scraped": 0,
                "jobs_filtered": 0,
                "resumes_generated": 0,
                "duration_seconds": 0,
                "resume_paths": []
            }
        
        # Step 2: Filter (load from DB to get Job objects)
        filtered_jobs = self.filter_jobs(
            jobs=None,  # Load from database to get proper Job objects
            use_keyword=True,
            use_ai=True,
            ai_threshold=ai_threshold,
            update_db=True
        )
        
        # Step 3: Generate resumes - DISABLED to save tokens and time
        # Resume generation can now be triggered manually from the dashboard
        logger.info("\n⏭️  Skipping automatic resume generation (use dashboard to build resumes)")
        logger.info("   This saves both API tokens and processing time")
        resume_paths = {}
        
        # Calculate duration
        duration = (datetime.now() - start_time).total_seconds()
        
        # Summary
        summary = {
            "jobs_scraped": len(scraped_jobs),
            "jobs_filtered": len(filtered_jobs),
            "resumes_generated": 0,  # No longer auto-generated
            "duration_seconds": duration,
            "resume_paths": []
        }
        
        logger.info(f"\n{'='*60}")
        logger.info(f"PIPELINE COMPLETE")
        logger.info(f"{'='*60}")
        logger.info(f"Jobs scraped: {summary['jobs_scraped']}")
        logger.info(f"Jobs passed filters: {summary['jobs_filtered']}")
        logger.info(f"Resumes generated: {summary['resumes_generated']}")
        logger.info(f"Duration: {duration:.1f} seconds")
        logger.info(f"{'='*60}\n")
        
        return summary
    
    def get_statistics(self) -> Dict[str, any]:
        """Get statistics about the database and operations."""
        logger.info(f"{'='*60}")
        logger.info(f"STATISTICS")
        logger.info(f"{'='*60}")
        
        stats = self.db.get_statistics()
        
        logger.info(f"\nDatabase Statistics:")
        logger.info(f"  Total jobs: {stats['total_jobs']}")
        logger.info(f"  By source: {stats['by_source']}")
        logger.info(f"  Applied: {stats['applied']}")
        logger.info(f"  With resumes: {stats['with_resume']}")
        logger.info(f"  Avg relevance score: {stats['avg_relevance_score']:.3f}")
        logger.info(f"  Avg keyword matches: {stats['avg_keyword_matches']:.1f}")
        
        return stats
    
    def list_jobs(
        self,
        filter_type: str = "all",
        limit: int = 20
    ) -> List[Job]:
        """
        List jobs from database with optional filtering.
        
        Args:
            filter_type: Type of filter (all, relevant, applied, no_resume)
            limit: Maximum number of jobs to show
        
        Returns:
            List of Job objects
        """
        logger.info(f"{'='*60}")
        logger.info(f"LISTING JOBS ({filter_type.upper()})")
        logger.info(f"{'='*60}\n")
        
        # Apply filters
        if filter_type == "relevant":
            jobs = self.db.search_jobs(
                filters={"relevance_score": (">=", 0.6)}
            )
        elif filter_type == "applied":
            jobs = self.db.search_jobs(
                filters={"applied": ("==", True)}
            )
        elif filter_type == "no_resume":
            jobs = self.db.search_jobs(
                filters={"resume_path": ("==", None)}
            )
        else:
            jobs = self.db.get_all_jobs()
        
        # Limit results
        if limit and len(jobs) > limit:
            jobs = jobs[:limit]
        
        # Display jobs
        for i, job in enumerate(jobs, 1):
            logger.info(f"{i}. {job.title} at {job.company}")
            logger.info(f"   Location: {job.location}")
            logger.info(f"   Source: {job.source}")
            if job.relevance_score:
                logger.info(f"   Relevance: {job.relevance_score:.2f}")
            if job.keyword_match_count:
                logger.info(f"   Keywords: {job.keyword_match_count}")
            if job.resume_path:
                logger.info(f"   Resume: {job.resume_path}")
            logger.info(f"   URL: {job.url}\n")
        
        logger.info(f"Showing {len(jobs)} jobs")
        return jobs


def main():
    """Main entry point with CLI argument parsing."""
    parser = argparse.ArgumentParser(
        description="JobSeeker AI - Automated job search and resume tailoring",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py scrape --source remoteok --limit 50
  python main.py filter --threshold 0.6
  python main.py generate-resumes --min-score 0.6 --max 5
  python main.py full-run --source remoteok --threshold 0.6 --verbose
  python main.py stats
  python main.py list-jobs --filter relevant --limit 10
        """
    )
    
    # Global arguments
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose (DEBUG) logging")
    parser.add_argument("--log-file", action="store_true", help="Also log to file in ./logs/")
    
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")
    
    # Scrape command
    scrape_parser = subparsers.add_parser("scrape", help="Scrape jobs from a source")
    scrape_parser.add_argument("--source", default="remoteok", help="Job board to scrape")
    scrape_parser.add_argument("--limit", type=int, help="Max jobs to scrape")
    scrape_parser.add_argument("--no-save", action="store_true", help="Don't save to database")
    scrape_parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose logging")
    scrape_parser.add_argument("--log-file", action="store_true", help="Log to file")
    
    # Filter command
    filter_parser = subparsers.add_parser("filter", help="Filter jobs in database")
    filter_parser.add_argument("--threshold", type=float, default=0.6, help="AI relevance threshold")
    filter_parser.add_argument("--no-keyword", action="store_true", help="Skip keyword filter")
    filter_parser.add_argument("--no-ai", action="store_true", help="Skip AI filter")
    filter_parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose logging")
    filter_parser.add_argument("--log-file", action="store_true", help="Log to file")
    
    # Generate resumes command
    gen_parser = subparsers.add_parser("generate-resumes", help="Generate tailored resumes")
    gen_parser.add_argument("--min-score", type=float, default=0.6, help="Minimum relevance score")
    gen_parser.add_argument("--max", type=int, help="Maximum resumes to generate")
    gen_parser.add_argument("--output-dir", default="data/resumes", help="Output directory")
    gen_parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose logging")
    gen_parser.add_argument("--log-file", action="store_true", help="Log to file")
    
    # Full run command
    full_parser = subparsers.add_parser("full-run", help="Run full pipeline")
    full_parser.add_argument("--source", default="remoteok", help="Job board to scrape")
    full_parser.add_argument("--limit", type=int, help="Max jobs to scrape")
    full_parser.add_argument("--threshold", type=float, default=0.6, help="AI relevance threshold")
    full_parser.add_argument("--max-resumes", type=int, help="Max resumes to generate")
    full_parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose (DEBUG) logging")
    full_parser.add_argument("--log-file", action="store_true", help="Also log to file in ./logs/")
    
    # Stats command
    subparsers.add_parser("stats", help="Show database statistics")
    
    # List jobs command
    list_parser = subparsers.add_parser("list-jobs", help="List jobs from database")
    list_parser.add_argument("--filter", default="all", 
                            choices=["all", "relevant", "applied", "no_resume"],
                            help="Filter type")
    list_parser.add_argument("--limit", type=int, default=20, help="Max jobs to show")
    
    args = parser.parse_args()
    
    # Setup logging based on arguments (with defaults for commands that don't have verbose)
    log_level = "DEBUG" if getattr(args, 'verbose', False) else "INFO"
    log_to_file = getattr(args, 'log_file', False)
    setup_logger(name="jobseeker-ai", level=log_level, log_to_file=log_to_file)
    
    if not args.command:
        parser.print_help()
        return 1
    
    try:
        # Initialize orchestrator
        app = JobSeekerAI()
        
        # Execute command
        if args.command == "scrape":
            app.scrape_jobs(
                source=args.source,
                limit=args.limit,
                save_to_db=not args.no_save
            )
        
        elif args.command == "filter":
            app.filter_jobs(
                use_keyword=not args.no_keyword,
                use_ai=not args.no_ai,
                ai_threshold=args.threshold,
                update_db=True
            )
        
        elif args.command == "generate-resumes":
            app.generate_resumes(
                min_score=args.min_score,
                max_resumes=args.max,
                output_dir=args.output_dir,
                update_db=True
            )
        
        elif args.command == "full-run":
            app.full_run(
                source=args.source,
                scrape_limit=args.limit,
                ai_threshold=args.threshold,
                max_resumes=args.max_resumes
            )
        
        elif args.command == "stats":
            app.get_statistics()
        
        elif args.command == "list-jobs":
            app.list_jobs(
                filter_type=args.filter,
                limit=args.limit
            )
        
        logger.info("\n✓ Command completed successfully")
        return 0
        
    except Exception as e:
        logger.error(f"\n✗ Error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())