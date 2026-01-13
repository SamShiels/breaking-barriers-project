import unittest
from unittest.mock import patch, MagicMock
import json
import index

class TestProcessPaper(unittest.TestCase):
    
    @patch('index.textract_client')
    def test_extract_text_from_pdf(self, mock_textract):
        mock_textract.start_document_text_detection.return_value = {'JobId': 'test-job-id'}
        mock_textract.get_document_text_detection.return_value = {
            'JobStatus': 'SUCCEEDED',
            'Blocks': [
                {'BlockType': 'LINE', 'Text': 'Line 1'},
                {'BlockType': 'LINE', 'Text': 'Line 2'}
            ]
        }
        
        result = index.extract_text_from_pdf('test-bucket', 'test.pdf')
        assert 'Line 1' in result
        assert 'Line 2' in result
    
    @patch('index.bedrock_runtime')
    def test_call_bedrock(self, mock_bedrock):
        mock_response = MagicMock()
        mock_response['body'].read.return_value = json.dumps({
            'content': [{'text': 'Summary result'}]
        }).encode()
        mock_bedrock.invoke_model.return_value = mock_response
        
        result = index.call_bedrock('Summarize:', 'Test document')
        assert result == 'Summary result'
    
    @patch('index.bedrock_agent_runtime')
    def test_perform_rag(self, mock_agent):
        mock_agent.retrieve_and_generate.return_value = {
            'output': {'text': 'RAG result'}
        }
        
        result = index.perform_rag('test query', 'kb-123')
        assert result == 'RAG result'
    
    @patch('index.extract_text_from_pdf')
    def test_handler_extract(self, mock_extract):
        mock_extract.return_value = 'Extracted text'
        
        event = {'bucket': 'test-bucket', 'key': 'test.pdf', 'operation': 'extract'}
        result = index.handler(event, None)
        
        assert result['statusCode'] == 200
        assert result['text'] == 'Extracted text'
    
    @patch('index.call_bedrock')
    def test_handler_bedrock(self, mock_bedrock):
        mock_bedrock.return_value = 'Bedrock result'
        
        event = {'bucket': 'test-bucket', 'key': 'test.pdf', 'operation': 'bedrock', 'text': 'doc text'}
        result = index.handler(event, None)
        
        assert result['statusCode'] == 200
        assert result['result'] == 'Bedrock result'

if __name__ == '__main__':
    unittest.main()
