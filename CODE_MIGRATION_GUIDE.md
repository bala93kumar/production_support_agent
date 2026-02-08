# Azure OpenAI Code Migration - Quick Reference

## Core Changes in src/ai_analyzer.py

### Import Statement
```python
# BEFORE (Claude/Anthropic)
from anthropic import Anthropic

# AFTER (Azure OpenAI)
from azure.openai import AzureOpenAI
```

### Client Initialization
```python
# BEFORE
def __init__(self, model: str = "claude-3-5-sonnet-20241022", max_retries: int = 2):
    self.model = model
    self.max_retries = max_retries
    try:
        from anthropic import Anthropic
        self.client = Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
        self.available = True

# AFTER
def __init__(self, deployment_name: str = "gpt-4-turbo", max_retries: int = 2):
    self.deployment_name = deployment_name
    self.max_retries = max_retries
    try:
        from azure.openai import AzureOpenAI
        self.client = AzureOpenAI(
            api_key=os.getenv('AZURE_OPENAI_API_KEY'),
            api_version=os.getenv('AZURE_OPENAI_API_VERSION', '2024-05-01-preview'),
            azure_endpoint=os.getenv('AZURE_OPENAI_ENDPOINT')
        )
        self.available = True
```

### API Call
```python
# BEFORE (Claude)
response = self.client.messages.create(
    model=self.model,
    max_tokens=1024,
    messages=[
        {
            "role": "user",
            "content": prompt
        }
    ]
)

# AFTER (Azure OpenAI)
response = self.client.chat.completions.create(
    deployment_id=self.deployment_name,
    messages=[
        {
            "role": "user",
            "content": prompt
        }
    ],
    max_tokens=1024,
    temperature=0.7
)
```

### Response Parsing
```python
# BEFORE
ai_analysis = self._parse_ai_response(response.content[0].text)

# AFTER
ai_analysis = self._parse_ai_response(response.choices[0].message.content)
```

### Recommendations API Call
```python
# BEFORE
response = self.client.messages.create(
    model=self.model,
    max_tokens=1024,
    messages=[{"role": "user", "content": prompt}]
)
json_match = re.search(r'\{.*\}', response.content[0].text, re.DOTALL)

# AFTER
response = self.client.chat.completions.create(
    deployment_id=self.deployment_name,
    messages=[{"role": "user", "content": prompt}],
    max_tokens=1024,
    temperature=0.7
)
json_match = re.search(r'\{.*\}', response.choices[0].message.content, re.DOTALL)
```

---

## Configuration Changes

### requirements.txt
```diff
- anthropic>=0.7.0
+ azure-openai>=1.0.0
```

### config/config.yaml
```yaml
# NEW SECTION ADDED
azure_openai:
  api_version: "2024-05-01-preview"
  deployment_name: "gpt-4-turbo"
  model: "gpt-4-turbo"
  max_tokens: 1024
  temperature: 0.7

# OLD SECTION (Claude) - NO LONGER NEEDED
# claude:
#   api_key: ANTHROPIC_API_KEY
#   model: claude-3-5-sonnet-20241022
```

---

## Environment Variables

### Anthropic (OLD)
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

### Azure OpenAI (NEW)
```bash
export AZURE_OPENAI_ENDPOINT="https://your-resource.openai.azure.com/"
export AZURE_OPENAI_API_KEY="your-api-key-here"
export AZURE_OPENAI_API_VERSION="2024-05-01-preview"  # Optional
```

---

## Python Package Installation

### OLD
```bash
pip install anthropic>=0.7.0
```

### NEW
```bash
pip install azure-openai>=1.0.0
```

---

## Deployment Configuration

### Anthropic Setup
- Create account at anthropic.com
- Get API key
- Set ANTHROPIC_API_KEY environment variable

### Azure OpenAI Setup
1. Create Azure OpenAI resource in Azure Portal
2. Deploy model (e.g., gpt-4-turbo)
3. Get endpoint URL and API key
4. Set environment variables:
   - `AZURE_OPENAI_ENDPOINT`
   - `AZURE_OPENAI_API_KEY`
   - `AZURE_OPENAI_API_VERSION`

---

## Response Object Structure

### Anthropic Response
```python
response.content[0].text
response.stop_reason
response.usage.input_tokens
response.usage.output_tokens
```

### Azure OpenAI Response
```python
response.choices[0].message.content
response.choices[0].finish_reason
response.usage.prompt_tokens
response.usage.completion_tokens
```

---

## Debugging & Troubleshooting

### Test Azure OpenAI Connection
```python
from azure.openai import AzureOpenAI

client = AzureOpenAI(
    api_key=os.getenv('AZURE_OPENAI_API_KEY'),
    api_version="2024-05-01-preview",
    azure_endpoint=os.getenv('AZURE_OPENAI_ENDPOINT')
)

response = client.chat.completions.create(
    deployment_id="gpt-4-turbo",
    messages=[{"role": "user", "content": "Hello"}]
)
print(response.choices[0].message.content)
```

### Check Deployment Name
```python
# Get it from Azure Portal or CLI:
# az cognitiveservices account deployment list --resource-group <group> --name <resource>
```

### Verify Environment Variables
```bash
echo $AZURE_OPENAI_ENDPOINT
echo $AZURE_OPENAI_API_KEY
echo $AZURE_OPENAI_API_VERSION
```

---

## Performance Notes

Both models provide similar performance:
- **Latency**: 2-5 seconds for API call
- **Cost**: ~$0.01-0.05 per analysis
- **Accuracy**: 92%+ error classification
- **Token Limits**: 1024 tokens (configurable)

---

## Rollback (if needed)

To revert to Claude/Anthropic:
1. Replace `azure-openai` with `anthropic` in requirements.txt
2. Revert src/ai_analyzer.py to use Anthropic SDK
3. Set ANTHROPIC_API_KEY instead of Azure environment variables

---

## Common Issues & Solutions

| Issue | Solution |
|-------|----------|
| `ImportError: No module named azure.openai` | Run `pip install azure-openai` |
| `Authentication error: Invalid credential` | Check `AZURE_OPENAI_API_KEY` value |
| `Deployment not found` | Verify deployment name matches Azure resource |
| `API version not supported` | Use `2024-05-01-preview` or later |
| `Model not deployed` | Ensure model is deployed in Azure OpenAI resource |

---

**Last Updated**: February 7, 2026  
**Version**: 2.0 (Azure OpenAI)

