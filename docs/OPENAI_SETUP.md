# Setting Up OpenAI API Key

The AI filter uses OpenAI's GPT models to intelligently score job relevance. To use this feature:

## Step 1: Get an API Key

1. Go to [platform.openai.com](https://platform.openai.com/)
2. Sign up or log in
3. Navigate to API Keys section
4. Click "Create new secret key"
5. Copy your key (starts with `sk-...`)

## Step 2: Add to Configuration

Edit `config.yaml`:

```yaml
openai:
  enabled: true
  api_key: "sk-your-actual-api-key-here"
  model: "gpt-4o-mini"  # Cheapest and fastest
```

## Step 3: Test It

Run the filter test:
```bash
python tests/test_filters.py
```

## Cost Estimates

| Model | Cost per Job | 100 Jobs | Quality |
|-------|--------------|----------|---------|
| gpt-4o-mini | $0.0001 | $0.01 | Good |
| gpt-4o | $0.0005 | $0.05 | Better |
| gpt-4 | $0.001 | $0.10 | Best |

## Recommended Model

**gpt-4o-mini** - Best balance of cost and quality for job filtering.

## Without API Key

The system will still work! It will:
- ✅ Use keyword filtering (fast, free)
- ⚠️ Skip AI filtering
- ✅ Save jobs to database

## Rate Limits (Free Tier)

- 60 requests per minute
- 200 requests per day

For large job batches, consider:
- Rate limiting in code (add delays)
- Batch processing
- Upgrade to paid tier

## Security

⚠️ **Never commit your API key to Git!**

Add to `.gitignore`:
```
config.yaml
*.env
```

Consider using environment variables:
```bash
export OPENAI_API_KEY="sk-..."
```

Then in code:
```python
import os
api_key = os.getenv('OPENAI_API_KEY')
```
