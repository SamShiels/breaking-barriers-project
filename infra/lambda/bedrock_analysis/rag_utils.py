import boto3
import json

def get_paper_recommendations(paper_content: str, paper_metadata: dict, knowledge_base_id: str, region: str = 'us-west-2') -> dict:
    """Get paper recommendations using Bedrock Knowledge Base."""
    bedrock_agent = boto3.client('bedrock-agent-runtime', region_name=region)
    sts = boto3.client('sts', region_name=region)
    account_id = sts.get_caller_identity()['Account']
    
    query = f"""{paper_content[:50000]}

Based on the above paper content, find similar research papers that:
- Share similar methodologies or research approaches
- Address related topics or research questions
- Have comparable findings or conclusions

Provide the most relevant papers with their key findings and how they relate to this work."""
    
    try:
        response = bedrock_agent.retrieve_and_generate(
            input={'text': query},
            retrieveAndGenerateConfiguration={
                'type': 'KNOWLEDGE_BASE',
                'knowledgeBaseConfiguration': {
                    'knowledgeBaseId': knowledge_base_id,
                    'modelArn': f'arn:aws:bedrock:{region}:{account_id}:inference-profile/us.anthropic.claude-sonnet-4-5-20250929-v1:0',
                    'retrievalConfiguration': {
                        'vectorSearchConfiguration': {
                            'numberOfResults': 5
                        }
                    },
                    'generationConfiguration': {
                        'inferenceConfig': {
                            'textInferenceConfig': {
                                'temperature': 0.2
                            }
                        }
                    }
                }
            }
        )
        
        return {
            'recommendations': response['output']['text'],
            'citations': [
                {
                    'content': cite.get('retrievedReferences', [{}])[0].get('content', {}).get('text', ''),
                    'location': cite.get('retrievedReferences', [{}])[0].get('location', {})
                }
                for cite in response.get('citations', [])
            ]
        }
    except Exception as e:
        print(f"RAG query failed: {str(e)}")
        return {'recommendations': 'No recommendations available', 'citations': []}
