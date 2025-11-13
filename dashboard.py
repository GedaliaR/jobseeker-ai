"""
Simple web dashboard for JobSeeker AI database viewer.
Run with: python dashboard.py
"""

from flask import Flask, render_template, jsonify, request, send_file
from src.db.database import Database
from src.db.models import Job
from src.utils.config import load_config
from src.utils.logger import get_logger
from src.resume_builder.resume_generator import ResumeGenerator
from datetime import datetime
import json
import os
import threading
import uuid

logger = get_logger()

app = Flask(__name__)
app.config['JSON_SORT_KEYS'] = False

# Initialize database
config = load_config()
db = Database(config)

# Initialize resume generator
base_resume_path = config.get('user', {}).get('base_resume_path', './data/base_resume.docx')
resume_generator = ResumeGenerator(base_resume_path)

# Store for background task progress
pipeline_tasks = {}


@app.route('/')
def index():
    """Main dashboard page."""
    return render_template('dashboard.html')


@app.route('/api/jobs')
def get_jobs():
    """API endpoint to get all jobs with optional filtering."""
    try:
        with db.get_session() as session:
            # Get filter parameters
            source = request.args.get('source')
            applied = request.args.get('applied')
            search = request.args.get('search', '').lower()
            
            # Start with all jobs
            query = session.query(Job)
            
            # Apply filters
            if source and source != 'all':
                query = query.filter(Job.source == source)
            
            if applied == 'true':
                query = query.filter(Job.applied == True)
            elif applied == 'false':
                query = query.filter(Job.applied == False)
            
            # Execute query
            jobs = query.all()
            
            # Convert to dict and apply search filter
            jobs_data = []
            for job in jobs:
                job_dict = job.to_dict()
                
                # Apply text search if provided
                if search:
                    searchable_text = f"{job_dict['title']} {job_dict['company']} {job_dict['location']}".lower()
                    if search not in searchable_text:
                        continue
                
                jobs_data.append(job_dict)
            
            # Sort by date_scraped (newest first)
            jobs_data.sort(key=lambda x: x['date_scraped'] or '', reverse=True)
            
            return jsonify({
                'success': True,
                'count': len(jobs_data),
                'jobs': jobs_data
            })
    
    except Exception as e:
        logger.error(f"Error fetching jobs: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/stats')
def get_stats():
    """API endpoint to get database statistics."""
    try:
        with db.get_session() as session:
            total_jobs = session.query(Job).count()
            applied_jobs = session.query(Job).filter(Job.applied == True).count()
            
            # Count by source
            sources = {}
            jobs = session.query(Job).all()
            for job in jobs:
                sources[job.source] = sources.get(job.source, 0) + 1
            
            # Get average relevance score
            scores = [job.relevance_score for job in jobs if job.relevance_score is not None]
            avg_score = sum(scores) / len(scores) if scores else None
            
            return jsonify({
                'success': True,
                'stats': {
                    'total_jobs': total_jobs,
                    'applied_jobs': applied_jobs,
                    'not_applied': total_jobs - applied_jobs,
                    'sources': sources,
                    'avg_relevance_score': round(avg_score, 2) if avg_score else None
                }
            })
    
    except Exception as e:
        logger.error(f"Error fetching stats: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/job/<job_hash>')
def get_job(job_hash):
    """API endpoint to get a single job by hash."""
    try:
        with db.get_session() as session:
            job = session.query(Job).filter(Job.job_hash == job_hash).first()
            
            if not job:
                return jsonify({
                    'success': False,
                    'error': 'Job not found'
                }), 404
            
            return jsonify({
                'success': True,
                'job': job.to_dict()
            })
    
    except Exception as e:
        logger.error(f"Error fetching job: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/jobs/<job_hash>/apply', methods=['POST'])
def mark_applied(job_hash):
    """Mark a job as applied"""
    try:
        with db.get_session() as session:
            job = session.query(Job).filter(Job.job_hash == job_hash).first()
            if not job:
                return jsonify({'success': False, 'error': 'Job not found'}), 404
            
            job.applied = True
            session.commit()
            return jsonify({'success': True, 'message': 'Job marked as applied'})
    except Exception as e:
        logger.error(f"Error marking job as applied: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/jobs/<job_hash>', methods=['DELETE'])
def delete_job(job_hash):
    """Delete a job"""
    try:
        with db.get_session() as session:
            job = session.query(Job).filter(Job.job_hash == job_hash).first()
            if not job:
                return jsonify({'success': False, 'error': 'Job not found'}), 404
            
            session.delete(job)
            session.commit()
            return jsonify({'success': True, 'message': 'Job deleted'})
    except Exception as e:
        logger.error(f"Error deleting job: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/jobs/<job_hash>/build-resume', methods=['POST'])
def build_resume(job_hash):
    """Build a tailored resume for a specific job"""
    try:
        with db.get_session() as session:
            job = session.query(Job).filter(Job.job_hash == job_hash).first()
            if not job:
                return jsonify({'success': False, 'error': 'Job not found'}), 404
            
            # Generate tailored resume
            logger.info(f"Building resume for: {job.title} at {job.company}")
            resume_path = resume_generator.generate_tailored_resume(job, output_dir="data/resumes")
            
            if not resume_path:
                return jsonify({'success': False, 'error': 'Failed to generate resume'}), 500
            
            # Update job with resume path
            job.resume_path = resume_path
            session.commit()
            
            # Get statistics
            stats = resume_generator.get_statistics()
            
            return jsonify({
                'success': True,
                'message': 'Resume generated successfully',
                'resume_path': resume_path,
                'cost': stats.get('total_cost', 0)
            })
    except Exception as e:
        logger.error(f"Error building resume: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/jobs/<job_hash>/resume', methods=['GET'])
def get_resume(job_hash):
    """Serve the resume file for preview/download"""
    try:
        with db.get_session() as session:
            job = session.query(Job).filter(Job.job_hash == job_hash).first()
            if not job:
                return jsonify({'success': False, 'error': 'Job not found'}), 404
            
            if not job.resume_path or not os.path.exists(job.resume_path):
                return jsonify({'success': False, 'error': 'Resume not found'}), 404
            
            # Send the file
            return send_file(
                job.resume_path,
                as_attachment=False,
                download_name=os.path.basename(job.resume_path),
                mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            )
    except Exception as e:
        logger.error(f"Error serving resume: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/scraper/config', methods=['GET'])
def get_scraper_config():
    """Get available scraper sources and config options"""
    try:
        # Get available sources
        sources = ['remoteok', 'indeed', 'linkedin', 'wellfound']
        
        # Get config defaults
        scraping_config = config.get('scraping', {})
        filtering_config = config.get('filtering', {})
        
        return jsonify({
            'success': True,
            'config': {
                'sources': sources,
                'default_source': 'remoteok',
                'default_limit': scraping_config.get('max_jobs_per_source', 50),
                'default_threshold': filtering_config.get('ai_filter', {}).get('min_relevance_score', 0.6)
            }
        })
    except Exception as e:
        logger.error(f"Error getting scraper config: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/scraper/start', methods=['POST'])
def start_scraper():
    """Start the scraping pipeline in background"""
    try:
        data = request.json
        source = data.get('source', 'remoteok')
        limit = data.get('limit', 50)
        threshold = data.get('threshold', 0.6)
        
        # Generate task ID
        task_id = str(uuid.uuid4())
        
        # Initialize task status
        pipeline_tasks[task_id] = {
            'status': 'starting',
            'progress': 0,
            'message': 'Initializing pipeline...',
            'results': None,
            'error': None
        }
        
        # Start background thread
        thread = threading.Thread(
            target=run_pipeline_background,
            args=(task_id, source, limit, threshold)
        )
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'success': True,
            'task_id': task_id,
            'message': 'Pipeline started'
        })
        
    except Exception as e:
        logger.error(f"Error starting scraper: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/scraper/status/<task_id>', methods=['GET'])
def get_scraper_status(task_id):
    """Get the status of a running pipeline task"""
    try:
        if task_id not in pipeline_tasks:
            return jsonify({'success': False, 'error': 'Task not found'}), 404
        
        task = pipeline_tasks[task_id]
        return jsonify({
            'success': True,
            'task': task
        })
    except Exception as e:
        logger.error(f"Error getting scraper status: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


def run_pipeline_background(task_id, source, limit, threshold):
    """Run the full pipeline in background and update progress"""
    from main import JobSeekerAI
    
    try:
        # Update status: Starting
        pipeline_tasks[task_id].update({
            'status': 'running',
            'progress': 5,
            'message': 'Initializing JobSeeker AI...'
        })
        
        # Initialize
        app_instance = JobSeekerAI()
        
        # Step 1: Scrape
        pipeline_tasks[task_id].update({
            'progress': 10,
            'message': f'Scraping jobs from {source.upper()}...'
        })
        
        scraped_jobs = app_instance.scrape_jobs(source=source, limit=limit, save_to_db=True)
        
        pipeline_tasks[task_id].update({
            'progress': 40,
            'message': f'Scraped {len(scraped_jobs)} jobs'
        })
        
        if not scraped_jobs:
            pipeline_tasks[task_id].update({
                'status': 'completed',
                'progress': 100,
                'message': 'No jobs found',
                'results': {
                    'jobs_scraped': 0,
                    'jobs_filtered': 0
                }
            })
            return
        
        # Step 2: Filter with keywords
        pipeline_tasks[task_id].update({
            'progress': 50,
            'message': 'Filtering jobs using keywords...'
        })
        
        # Load from DB and filter
        filtered_jobs = app_instance.filter_jobs(
            jobs=None,
            use_keyword=True,
            use_ai=False,
            update_db=True
        )
        
        pipeline_tasks[task_id].update({
            'progress': 60,
            'message': f'{len(filtered_jobs)} jobs passed keyword filter'
        })
        
        # Step 3: AI Filter
        pipeline_tasks[task_id].update({
            'progress': 65,
            'message': 'Filtering jobs using AI...'
        })
        
        filtered_jobs = app_instance.filter_jobs(
            jobs=filtered_jobs,
            use_keyword=False,
            use_ai=True,
            ai_threshold=threshold,
            update_db=True
        )
        
        pipeline_tasks[task_id].update({
            'progress': 95,
            'message': f'{len(filtered_jobs)} jobs passed AI filter (threshold: {threshold})'
        })
        
        # Complete
        pipeline_tasks[task_id].update({
            'status': 'completed',
            'progress': 100,
            'message': 'Pipeline completed successfully!',
            'results': {
                'jobs_scraped': len(scraped_jobs),
                'jobs_filtered': len(filtered_jobs),
                'threshold': threshold
            }
        })
        
    except Exception as e:
        logger.error(f"Error in pipeline background task: {e}", exc_info=True)
        pipeline_tasks[task_id].update({
            'status': 'error',
            'progress': 0,
            'message': 'Pipeline failed',
            'error': str(e)
        })


def main():
    """Run the dashboard server."""
    print("\n" + "="*60)
    print("🚀 JobSeeker AI Dashboard")
    print("="*60)
    print("\n📊 Dashboard will be available at:")
    print("   http://localhost:5000")
    print("\n🛑 Press CTRL+C to stop the server\n")
    print("="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)


if __name__ == '__main__':
    main()
