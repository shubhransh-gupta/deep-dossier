import json
from deep_dossier.mcp_server import handle_mcp_request


def test_mcp_initialize_and_list_tools():
    init_resp = handle_mcp_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert init_resp["result"]["serverInfo"]["name"] == "deep-dossier"

    list_resp = handle_mcp_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    tool_names = [t["name"] for t in list_resp["result"]["tools"]]
    assert "deep_research" in tool_names
    assert "score_source_credibility" in tool_names


def test_mcp_score_source_credibility_tool():
    resp = handle_mcp_request({
        "jsonrpc": "2.0",
        "id": 3,
        "method": "tools/call",
        "params": {
            "name": "score_source_credibility",
            "arguments": {"url": "https://arxiv.org/abs/2601.00001", "text_content": "arXiv:2601.00001 40% gain"},
        },
    })
    payload = json.loads(resp["result"]["content"][0]["text"])
    assert payload["domain"] == "arxiv.org"
    assert payload["score"] >= 70
