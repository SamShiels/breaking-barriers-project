import json
import os
import boto3
from pathlib import Path
from bda_utils import process_document_with_bda
from bedrock_utils import invoke_bedrock, process_llm
from helper_utils import save_dict_to_s3, parse_json_string, load_s3_text, parallel_execute
from rag_utils import get_paper_recommendations

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(os.environ['TABLE_NAME'])

METRICS_LIST = ['consort', 'strobe', 'arrive']
LLM_MODELS = {
    "claude sonnet 4.5": "us.anthropic.claude-sonnet-4-5-20250929-v1:0",
    "nova pro": "us.amazon.nova-pro-v1:0",
    "Meta Llama 4 Maverick 17B Instruct": "us.meta.llama4-maverick-17b-instruct-v1:0"
}
OUTPUT_STRUCTURE = "#IMPORTANT Your output must be a JSON only you must start with { and end with }"

def handler(event, context):
    """
    Lambda handler for paper analysis with BDA and Bedrock
    Supports both S3 event and direct invocation
    Metric is automatically retrieved from DynamoDB paperType field
    """
    try:
        # Handle S3 event trigger
        if 'Records' in event:
            record = event['Records'][0]
            bucket = record['s3']['bucket']['name']
            key = record['s3']['object']['key']
            
            # Extract paperId from key pattern: papers/{paperId}/paper.pdf
            parts = key.split('/')
            if len(parts) >= 2 and parts[0] == 'papers':
                paper_id = parts[1]
            else:
                raise ValueError(f"Invalid S3 key pattern: {key}")
            
            s3_input_path = f's3://{bucket}/{key}'
        else:
            # Direct invocation
            paper_id = event['paperId']
            s3_input_path = event['s3Uri']
            bucket = event.get('bucket', os.environ['BUCKET_NAME'])
        
        # Retrieve paper metadata from DynamoDB to get paperType
        response = table.get_item(
            Key={'PK': f'PAPER#{paper_id}', 'SK': 'METADATA'}
        )
        
        if 'Item' not in response:
            raise ValueError(f"Paper {paper_id} not found in DynamoDB")
        
        paper_type = response['Item'].get('paperType', '').lower()
        
        # Map paperType to metric
        if paper_type not in METRICS_LIST:
            raise ValueError(f"Invalid paperType: {paper_type}. Must be one of {METRICS_LIST}")
        
        metric = paper_type
        
        # Extract filename
        filename = Path(s3_input_path.replace('s3://', '').split('/', 1)[1]).stem
        s3_report_path = f's3://{bucket}/papers/{paper_id}/reports/{metric}_report.json'
        s3_markdown_path = f's3://{bucket}/papers/{paper_id}/markdown/paper.md'
        
        # Process document with BDA
        results = process_document_with_bda(
            bucket=bucket,
            input_s3_path=s3_input_path,
            region=os.environ.get('AWS_REGION', 'us-west-2'),
            final_output_path=f's3://{bucket}/papers/{paper_id}/bda_final'
        )
        
        # Save markdown
        markdown_content = "\n\n".join([
            f"## Page {page_idx}\n{content}"
            for page_idx, content in results.get('pages', {}).items()
        ])
        save_dict_to_s3({'markdown': markdown_content}, s3_markdown_path)
        
        # Load prompts
        system_prompt = load_s3_text(f's3://{bucket}/prompts/system_prompt.md')
        system_prompt_judge = load_s3_text(f's3://{bucket}/prompts/system_prompt_judge.md')
        prompt_judge = load_s3_text(f's3://{bucket}/prompts/llm_output_judge.md')
        
        llm_metrics = {}
        
        # Evaluate against specified metric with multiple LLMs
        prompt = load_s3_text(f's3://{bucket}/prompts/checklists/{metric}.md')
        metrics_json = json.loads(load_s3_text(f's3://{bucket}/prompts/checklists/{metric}.json'))
        
        # Execute in parallel across LLMs
        llm_results = parallel_execute(
            func=process_llm,
            items=list(LLM_MODELS.keys()),
            llm_models=LLM_MODELS,
            prompt=f"### DOCUMENT TO ASSESS {results} ###ASSESSMENT GUIDELINES {prompt} ###METRICS {metrics_json} {OUTPUT_STRUCTURE}",
            system_prompt=system_prompt,
            temperature=0.2,
            max_tokens=4000
        )
        
        # Store results per LLM
        for llm_name in LLM_MODELS.keys():
            llm_metrics[f"{metric}_{llm_name}"] = llm_results[llm_name]
        
        # Final judge evaluation
        final_judge = invoke_bedrock(
            prompt=f"{prompt_judge} ### Assessments to judge from different LLM models {llm_metrics} {OUTPUT_STRUCTURE}",
            system_prompt=system_prompt_judge,
            temperature=0.2,
            max_tokens=4000
        )
        
        final_judge = parse_json_string(final_judge)
        
        # Get paper recommendations from Knowledge Base
        recommendations = {}
        if os.environ.get('KNOWLEDGE_BASE_ID'):
            try:
                recommendations = get_paper_recommendations(
                    paper_content=markdown_content,
                    paper_metadata={
                        'name': response['Item'].get('name', ''),
                        'paperType': paper_type
                    },
                    knowledge_base_id=os.environ['KNOWLEDGE_BASE_ID'],
                    region=os.environ.get('AWS_REGION', 'us-west-2')
                )
            except Exception as e:
                print(f"Knowledge Base query failed: {str(e)}")
                recommendations = {'error': str(e)}
        
        final_report = {
            "llm_metrics": llm_metrics,
            "judge": final_judge,
            "recommendations": recommendations
        }
        
        # Save report
        save_dict_to_s3(final_report, s3_report_path)
        
        # Update DynamoDB
        overall_rating = final_judge.get('best_output', 3)
        update_expression = 'SET s3MarkdownUri = :md, reviewText = :review, overallRating = :rating'
        expression_values = {
            ':md': s3_markdown_path,
            ':review': json.dumps(final_report),
            ':rating': overall_rating
        }
        
        if recommendations:
            update_expression += ', recommendations = :rec'
            expression_values[':rec'] = json.dumps(recommendations)
        
        table.update_item(
            Key={'PK': f'PAPER#{paper_id}', 'SK': 'METADATA'},
            UpdateExpression=update_expression,
            ExpressionAttributeValues=expression_values
        )
        
        return {
            'statusCode': 200,
            'paperId': paper_id,
            'paperType': paper_type,
            'metric': metric,
            'reportPath': s3_report_path,
            'overallRating': overall_rating
        }
    
    except Exception as e:
        print(f"Error: {str(e)}")
        return {'statusCode': 500, 'error': str(e)}
