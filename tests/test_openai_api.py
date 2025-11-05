"""
Quick test to verify OpenAI API key is working.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils.config import load_config
from src.utils.logger import setup_logger
from openai import OpenAI

logger = setup_logger(level="INFO")

# Load config
config = load_config()
openai_config = config.get('openai', {})

logger.info("=" * 60)
logger.info("OpenAI API Key Verification")
logger.info("=" * 60)

# Check configuration
logger.info(f"Enabled: {openai_config.get('enabled')}")
logger.info(f"Model: {openai_config.get('model')}")

api_key = openai_config.get('api_key', '')
logger.info(f"API Key present: {bool(api_key)}")
logger.info(f"API Key length: {len(api_key)}")
logger.info(f"API Key prefix: {api_key[:10]}..." if len(api_key) > 10 else f"API Key: {api_key}")

# Try to initialize client
if not api_key or api_key == 'YOUR_API_KEY_HERE':
    logger.error("❌ No valid API key configured!")
    logger.info("\nPlease add your OpenAI API key to config.yaml:")
    logger.info("openai:")
    logger.info('  api_key: "sk-proj-..."')
    sys.exit(1)

logger.info("\n✓ API key looks valid, testing connection...")

try:
    client = OpenAI(api_key=api_key)
    
    # Make a simple test call
    logger.info("Making test API call...")
    response = client.chat.completions.create(
        model=openai_config.get('model', 'gpt-4o-mini'),
        messages=[
            {"role": "user", "content": "Say 'API test successful' and nothing else."}
        ],
        max_tokens=10
    )
    
    result = response.choices[0].message.content
    logger.info(f"✅ API Response: {result}")
    logger.info("\n🎉 OpenAI API is working correctly!")
    logger.info(f"Model: {response.model}")
    logger.info(f"Tokens used: {response.usage.total_tokens}")
    
except Exception as e:
    logger.error(f"❌ API call failed: {e}")
    logger.error(f"Error type: {type(e).__name__}")
    logger.error("\nPossible issues:")
    logger.error("1. Invalid API key")
    logger.error("2. API key lacks permissions")
    logger.error("3. Network/firewall issues")
    logger.error("4. OpenAI service down")
    
    import traceback
    logger.error("\nFull error:")
    traceback.print_exc()
    sys.exit(1)

logger.info("\n" + "=" * 60)
logger.info("Ready to use AI filter!")
logger.info("=" * 60)
