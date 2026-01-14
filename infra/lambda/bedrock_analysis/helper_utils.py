import json
import boto3
import re
from concurrent.futures import ThreadPoolExecutor, as_completed

def save_dict_to_s3(data: dict, s3_key_path: str) -> None:
    """Save dict to S3 as JSON."""
    s3 = boto3.client('s3')
    bucket, key = s3_key_path.replace('s3://', '').split('/', 1)
    s3.put_object(Bucket=bucket, Key=key, Body=json.dumps(data, indent=2))

def load_s3_text(s3_key_path: str) -> str:
    """Load text file from S3."""
    s3 = boto3.client('s3')
    bucket, key = s3_key_path.replace('s3://', '').split('/', 1)
    response = s3.get_object(Bucket=bucket, Key=key)
    return response['Body'].read().decode('utf-8')

def parse_json_string(json_string: str) -> dict:
    """Parse JSON string to dict, handling markdown code blocks and extra characters."""
    s = json_string.strip()
    
    # Remove markdown code blocks
    s = re.sub(r'^```(?:json)?\s*\n', '', s)
    s = re.sub(r'\n```\s*$', '', s)
    
    # Remove leading/trailing non-JSON characters
    s = re.sub(r'^[^{\[]+', '', s)
    s = re.sub(r'[^}\]]+$', '', s)
    
    # Handle truncated JSON
    if s.count('{') > s.count('}'):
        s += '}' * (s.count('{') - s.count('}'))
    
    return json.loads(s.strip())

def parallel_execute(func, items, **kwargs):
    """Execute function in parallel for all items."""
    results = {}
    with ThreadPoolExecutor(max_workers=len(items)) as executor:
        futures = {executor.submit(func, item=item, **kwargs): item for item in items}
        for future in as_completed(futures):
            item = futures[future]
            try:
                results[item] = future.result()
            except Exception as e:
                results[item] = {"error": str(e)}
    return results
