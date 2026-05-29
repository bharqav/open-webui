import ast
import json
from unittest.mock import MagicMock


def load_get_citation_source_from_tool_result():
    with open('open_webui/utils/middleware.py', encoding='utf-8') as f:
        code = f.read()

    start_str = 'def get_citation_source_from_tool_result('
    start_idx = code.find(start_str)
    if start_idx == -1:
        raise ValueError('Function not found in middleware.py')

    end_str = '\ndef split_content_and_whitespace('
    end_idx = code.find(end_str, start_idx)
    if end_idx == -1:
        func_code = code[start_idx:]
    else:
        func_code = code[start_idx:end_idx]

    scope = {
        'json': json,
        'ast': ast,
        'log': MagicMock(),
    }
    exec(func_code, scope)
    return scope['get_citation_source_from_tool_result']


# Load the function dynamically to avoid heavy environment import issues
get_citation_source_from_tool_result = load_get_citation_source_from_tool_result()


def test_get_citation_source_from_tool_result_search_web():
    tool_result = json.dumps([{'title': 'Example Title', 'link': 'https://example.com', 'snippet': 'Example Snippet'}])
    sources = get_citation_source_from_tool_result(tool_name='search_web', tool_params={}, tool_result=tool_result)
    assert len(sources) == 1
    assert sources[0]['source']['name'] == 'search_web'
    assert sources[0]['document'] == ['Example Title\nExample Snippet']
    assert sources[0]['metadata'] == [
        {'source': 'https://example.com', 'name': 'Example Title', 'url': 'https://example.com'}
    ]


def test_get_citation_source_from_tool_result_fetch_url():
    tool_result = 'Fetched page content'
    sources = get_citation_source_from_tool_result(
        tool_name='fetch_url', tool_params={'url': 'https://example.com/page'}, tool_result=tool_result
    )
    assert len(sources) == 1
    assert sources[0]['source']['name'] == 'https://example.com/page'
    assert sources[0]['document'] == ['Fetched page content']
    assert sources[0]['metadata'] == [
        {'source': 'https://example.com/page', 'name': 'https://example.com/page', 'url': 'https://example.com/page'}
    ]


def test_get_citation_source_from_tool_result_view_file():
    tool_result = json.dumps(
        {
            'filename': 'document.txt',
            'id': 'file_123',
            'content': 'File content goes here',
            'knowledge_name': 'Knowledge Base 1',
        }
    )
    sources = get_citation_source_from_tool_result(tool_name='view_file', tool_params={}, tool_result=tool_result)
    assert len(sources) == 1
    assert sources[0]['source']['id'] == 'file_123'
    assert sources[0]['source']['name'] == 'document.txt'
    assert sources[0]['source']['type'] == 'file'
    assert sources[0]['document'] == ['File content goes here']
    assert sources[0]['metadata'] == [
        {'file_id': 'file_123', 'name': 'document.txt', 'source': 'document.txt', 'knowledge_name': 'Knowledge Base 1'}
    ]


def test_get_citation_source_from_tool_result_query_knowledge_files():
    tool_result = json.dumps(
        [
            {'source': 'document1.txt', 'file_id': 'file_1', 'type': 'file', 'content': 'First chunk content'},
            {'source': 'document1.txt', 'file_id': 'file_1', 'type': 'file', 'content': 'Second chunk content'},
        ]
    )
    sources = get_citation_source_from_tool_result(
        tool_name='query_knowledge_files', tool_params={}, tool_result=tool_result
    )
    assert len(sources) == 1
    assert sources[0]['source']['id'] == 'file_1'
    assert sources[0]['source']['name'] == 'document1.txt'
    assert sources[0]['document'] == ['First chunk content', 'Second chunk content']


def test_get_citation_source_from_tool_result_mcp_fallback():
    # MCP / Generic tool result should fall back gracefully
    tool_result = 'Some MCP tool output'
    sources = get_citation_source_from_tool_result(
        tool_name='my_mcp_tool', tool_params={'query': 'test'}, tool_result=tool_result, tool_id='mcp_tool_id_123'
    )
    assert len(sources) == 1
    assert sources[0]['source']['name'] == 'my_mcp_tool'
    assert sources[0]['source']['type'] == 'tool'
    assert sources[0]['source']['id'] == 'mcp_tool_id_123'
    assert sources[0]['document'] == ['Some MCP tool output']
    assert sources[0]['metadata'] == [{'source': 'my_mcp_tool', 'name': 'my_mcp_tool'}]


def test_get_citation_source_from_tool_result_malformed_json():
    # If a list-expecting tool gets a malformed JSON, return []
    sources = get_citation_source_from_tool_result(tool_name='search_web', tool_params={}, tool_result='[malformed')
    assert sources == []


def test_get_citation_source_from_tool_result_error_in_dict():
    # If the tool result contains error key, it should return []
    tool_result = json.dumps({'error': 'Something failed'})
    sources = get_citation_source_from_tool_result(tool_name='view_file', tool_params={}, tool_result=tool_result)
    assert sources == []


def test_generic_tool_generates_citations():
    tool_name = 'sharepoint_search'
    tool_result = '{"url":"https://example.com"}'
    sources = get_citation_source_from_tool_result(tool_name=tool_name, tool_params={}, tool_result=tool_result)
    assert len(sources) > 0
    assert sources[0]['source']['name'] == 'sharepoint_search'


def test_get_citation_source_from_tool_result_view_knowledge_file():
    tool_result = json.dumps(
        {'filename': 'knowledge.txt', 'id': 'kb_file_456', 'content': 'Knowledge content', 'knowledge_name': 'KB Main'}
    )
    sources = get_citation_source_from_tool_result(
        tool_name='view_knowledge_file', tool_params={}, tool_result=tool_result
    )
    assert len(sources) == 1
    assert sources[0]['source']['id'] == 'kb_file_456'
    assert sources[0]['source']['name'] == 'knowledge.txt'
    assert sources[0]['source']['type'] == 'file'
