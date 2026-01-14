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
    
    # Build request body based on model type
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
            
    elif "nova" in model_id.lower():
        max_chars = (300000 - 1000) * 4
        prompt = prompt[:max_chars]
        
        body = {
            "schemaVersion": "messages-v1",
            "messages": [{"role": "user", "content": [{"text": prompt}]}],
            "inferenceConfig": {
                "max_new_tokens": max_tokens,
                "temperature": temperature,
                "top_p": top_p
            }
        }
        if system_prompt:
            body["system"] = [{"text": system_prompt}]
            
    elif "llama" in model_id.lower():
        max_chars = (128000 - 1000) * 4
        prompt = prompt[:max_chars]
        
        if system_prompt:
            full_prompt = f"<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\n{system_prompt}<|eot_id|><|start_header_id|>user<|end_header_id|>\n\n{prompt}<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n"
        else:
            full_prompt = f"<|begin_of_text|><|start_header_id|>user<|end_header_id|>\n\n{prompt}<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n"
        
        body = {
            "prompt": full_prompt,
            "max_gen_len": max_tokens,
            "temperature": temperature,
            "top_p": top_p
        }
    else:
        raise ValueError(f"Unsupported model: {model_id}")
    
    response = client.invoke_model(modelId=model_id, body=json.dumps(body))
    result = json.loads(response["body"].read())
    
    if "claude" in model_id.lower():
        return result["content"][0]["text"]
    elif "nova" in model_id.lower():
        return result["output"]["message"]["content"][0]["text"]
    elif "llama" in model_id.lower():
        return result["generation"]
    else:
        return result["content"][0]["text"]

def process_llm(item, **kwargs):
    """Process single LLM model."""
    from helper_utils import parse_json_string
    print(f"Processing {item}")
    response = invoke_bedrock(
        model_id=kwargs['llm_models'][item],
        prompt=kwargs['prompt'],
        system_prompt=kwargs['system_prompt'],
        temperature=kwargs['temperature'],
        max_tokens=kwargs['max_tokens']
    )
    return parse_json_string(response)
