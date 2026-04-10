"""Load MCP tool definitions from various formats."""

import json
import os


def load_tools(path):
    """Load MCP tool definitions from a JSON file.

    Supports:
      - JSON array of tool objects
      - JSON object with a "tools" key
      - Single tool object (wrapped into a list)

    Returns a list of tool dicts.
    Raises ValueError on invalid input.
    """
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    return _normalize(data)


def load_tools_from_string(text):
    """Load MCP tool definitions from a JSON string."""
    data = json.loads(text)
    return _normalize(data)


def load_config(path):
    """Load tools from an MCP client config file.

    Expects a JSON object with "mcpServers" mapping server names to
    config objects.  Each server config may contain a "tools" key.
    Returns a dict mapping server name -> list of tool dicts.
    """
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, dict):
        raise ValueError("Config file must be a JSON object")

    servers = data.get("mcpServers", {})
    if not isinstance(servers, dict):
        raise ValueError("mcpServers must be a JSON object")

    result = {}
    for name, server_cfg in servers.items():
        if isinstance(server_cfg, dict) and "tools" in server_cfg:
            result[name] = _normalize(server_cfg["tools"])
        else:
            result[name] = []
    return result


def _normalize(data):
    """Normalize various tool formats into a list of tool dicts."""
    if isinstance(data, list):
        tools = data
    elif isinstance(data, dict):
        if "tools" in data:
            tools = data["tools"]
            if not isinstance(tools, list):
                raise ValueError("'tools' key must contain a list")
        elif "name" in data:
            # Single tool object
            tools = [data]
        else:
            raise ValueError(
                "JSON object must have a 'tools' key or be a single tool with 'name'"
            )
    else:
        raise ValueError("Expected a JSON array or object")

    for i, tool in enumerate(tools):
        if not isinstance(tool, dict):
            raise ValueError(f"Tool at index {i} is not a JSON object")

    return tools
