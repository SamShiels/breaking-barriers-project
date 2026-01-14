import json
import boto3
from typing import Optional

def invoke_bedrock(
    prompt: str,
    model_id: str = "us.anthropic.claude-sonnet-4-5-20250929-v1:0",
    system_prompt: Optional[str] = None,
    temperature: float = 0.2,
    top_p: float = 0.999,
    max_tokens: int = 4096,
    region: str = "us-west-2"
) -> str:
    """Invoke Bedrock LLM with text input."""
    client = boto3.client("bedrock-runtime", region_name=region)
    
    # Auto-trim for Claude models (200K limit, 4 chars ≈ 1 token)
    if "claude" in model_id.lower():
        max_chars = (200000 - 1000) * 4
        prompt = prompt[:max_chars]
    
    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": max_tokens,
        "temperature": temperature,
        "messages": [{"role": "user", "content": prompt}]
    }
    
    if system_prompt:
        body["system"] = system_prompt
    
    try:
        response = client.invoke_model(modelId=model_id, body=json.dumps(body))
    except Exception:
        # Fallback to Claude Sonnet 4 if 4.5 fails
        model_id = "us.anthropic.claude-sonnet-4-20250514-v1:0"
        response = client.invoke_model(modelId=model_id, body=json.dumps(body))
    
    result = json.loads(response["body"].read())
    return result["content"][0]["text"]
