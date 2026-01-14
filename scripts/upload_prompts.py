#!/usr/bin/env python3
"""Upload prompts to S3 bucket for Lambda function"""
import boto3
import sys
from pathlib import Path

def upload_prompts(bucket_name: str):
    """Upload all prompts from assets/prompts to S3"""
    s3 = boto3.client('s3')
    base_path = Path(__file__).parent.parent / 'assets' / 'prompts'
    
    files = [
        'system_prompt.md',
        'system_prompt_judge.md',
        'llm_output_judge.md',
        'checklists/consort.md',
        'checklists/consort.json',
        'checklists/strobe.md',
        'checklists/strobe.json',
        'checklists/arrive.md',
        'checklists/arrive.json'
    ]
    
    for file in files:
        local_path = base_path / file
        s3_key = f'prompts/{file}'
        
        with open(local_path, 'rb') as f:
            s3.put_object(Bucket=bucket_name, Key=s3_key, Body=f.read())
        print(f'✓ Uploaded {s3_key}')
    
    print(f'\nSuccessfully uploaded {len(files)} files to s3://{bucket_name}/prompts/')

if __name__ == '__main__':
    if len(sys.argv) != 2:
        print('Usage: python upload_prompts.py <bucket-name>')
        sys.exit(1)
    
    upload_prompts(sys.argv[1])
