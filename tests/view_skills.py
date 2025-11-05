"""Quick script to view the updated skills section."""
import sys
sys.path.insert(0, '.')

from src.resume_builder.templates import ResumeTemplate

t = ResumeTemplate('data/base_resume.docx')
sections = t.extract_sections()

print('\n' + '=' * 70)
print('SKILLS SECTION (Updated Structure)')
print('=' * 70)
print(sections.get('skills', 'Not found'))
print('=' * 70)
print(f'\nLength: {len(sections.get("skills", ""))} characters')
print(f'Total resume length: {len(t.get_full_text())} characters')
