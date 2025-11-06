"""
Simple web dashboard for JobSeeker AI database viewer.
Run with: python dashboard.py
"""

from flask import Flask, render_template, jsonify, request
from src.db.database import Database
from src.db.models import Job
from src.utils.config import load_config
from src.utils.logger import get_logger
from datetime import datetime
import json

logger = get_logger()

app = Flask(__name__)
app.config['JSON_SORT_KEYS'] = False

# Initialize database
config = load_config()
db = Database(config)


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
