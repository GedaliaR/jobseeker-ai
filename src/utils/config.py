"""
Configuration loader for JobSeeker AI.
Loads and validates settings from config.yaml.
"""

import yaml
import os
from typing import Dict, Any


def load_config(config_path: str = "config.yaml") -> Dict[str, Any]:
    """
    Load configuration from YAML file.
    
    Args:
        config_path: Path to config.yaml file
        
    Returns:
        Dictionary containing configuration settings
        
    Raises:
        FileNotFoundError: If config file doesn't exist
        yaml.YAMLError: If config file is invalid
    """
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    # Validate required fields
    _validate_config(config)
    
    # Expand relative paths to absolute paths
    config = _expand_paths(config)
    
    return config


def _validate_config(config: Dict[str, Any]) -> None:
    """
    Validate that required configuration fields are present.
    
    Args:
        config: Configuration dictionary
        
    Raises:
        ValueError: If required fields are missing
    """
    required_sections = ['user', 'preferences', 'openai', 'storage']
    
    for section in required_sections:
        if section not in config:
            raise ValueError(f"Missing required configuration section: {section}")
    
    # Validate user section
    if 'base_resume_path' not in config['user']:
        raise ValueError("Missing 'base_resume_path' in user configuration")
    
    # Validate storage section
    if 'type' not in config['storage'] or 'db_path' not in config['storage']:
        raise ValueError("Missing storage type or db_path in configuration")
    
    # Validate OpenAI section
    if config['openai'].get('enabled') and not config['openai'].get('api_key'):
        raise ValueError("OpenAI is enabled but no API key provided")


def _expand_paths(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert relative paths in config to absolute paths.
    
    Args:
        config: Configuration dictionary
        
    Returns:
        Updated configuration with absolute paths
    """
    # Get the project root (assumes config.yaml is in root)
    project_root = os.path.dirname(os.path.abspath('config.yaml'))
    
    # Expand base_resume_path
    if config['user']['base_resume_path'].startswith('./'):
        config['user']['base_resume_path'] = os.path.join(
            project_root, 
            config['user']['base_resume_path'][2:]
        )
    
    # Expand db_path
    if config['storage']['db_path'].startswith('./'):
        config['storage']['db_path'] = os.path.join(
            project_root,
            config['storage']['db_path'][2:]
        )
    
    # Expand resume output directory
    if 'output' in config and 'resume_output_dir' in config['output']:
        if config['output']['resume_output_dir'].startswith('./'):
            config['output']['resume_output_dir'] = os.path.join(
                project_root,
                config['output']['resume_output_dir'][2:]
            )
    
    return config


def get_openai_config(config: Dict[str, Any]) -> Dict[str, str]:
    """
    Extract OpenAI-specific configuration.
    
    Args:
        config: Full configuration dictionary
        
    Returns:
        Dictionary with OpenAI settings
    """
    return {
        'api_key': config['openai'].get('api_key'),
        'model': config['openai'].get('model', 'gpt-4o-mini'),
        'enabled': config['openai'].get('enabled', True)
    }


def get_scraping_config(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract scraping-specific configuration.
    
    Args:
        config: Full configuration dictionary
        
    Returns:
        Dictionary with scraping settings
    """
    return config.get('scraping', {
        'max_jobs_per_source': 50,
        'search_queries': ['Software Developer'],
        'locations': ['Remote']
    })