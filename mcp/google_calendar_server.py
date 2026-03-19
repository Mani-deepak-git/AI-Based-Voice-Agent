"""
MCP Server for Google Calendar integration.
Implements Model Context Protocol tools for calendar operations.
"""

import os
import json
from typing import Any, Dict, List, Optional
from mcp.calendar_client import GoogleCalendarClient


class GoogleCalendarMCPServer:
    """MCP Server providing Google Calendar tools."""
    
    def __init__(self, credentials_path: str = "credentials.json"):
        """
        Initialize the MCP server.
        
        Args:
            credentials_path: Path to Google OAuth 2.0 credentials.
        """
        self.client = GoogleCalendarClient(credentials_path)
        self.tools = self._define_tools()
    
    def _define_tools(self) -> List[Dict[str, Any]]:
        """Define the MCP tools available."""
        return [
            {
                "name": "list_events",
                "description": "List all Google Calendar events in a date range",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "start_date": {
                            "type": "string",
                            "description": "Start date in YYYY-MM-DD format or RFC3339"
                        },
                        "end_date": {
                            "type": "string",
                            "description": "End date in YYYY-MM-DD format or RFC3339"
                        }
                    },
                    "required": ["start_date", "end_date"]
                }
            },
            {
                "name": "get_event_details",
                "description": "Get detailed information about a specific event",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "event_id": {
                            "type": "string",
                            "description": "ID of the event to retrieve"
                        }
                    },
                    "required": ["event_id"]
                }
            },
            {
                "name": "search_events",
                "description": "Search events by keyword in titles and descriptions",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "keyword": {
                            "type": "string",
                            "description": "Keyword to search for"
                        }
                    },
                    "required": ["keyword"]
                }
            },
            {
                "name": "create_event",
                "description": "Create a new calendar event after checking for conflicts",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "title": {
                            "type": "string",
                            "description": "Event title"
                        },
                        "date": {
                            "type": "string",
                            "description": "Date in YYYY-MM-DD format"
                        },
                        "start_time": {
                            "type": "string",
                            "description": "Start time in HH:MM format (24-hour)"
                        },
                        "end_time": {
                            "type": "string",
                            "description": "End time in HH:MM format (24-hour)"
                        },
                        "description": {
                            "type": "string",
                            "description": "Event description (optional)"
                        },
                        "location": {
                            "type": "string",
                            "description": "Event location (optional)"
                        }
                    },
                    "required": ["title", "date", "start_time", "end_time"]
                }
            }
        ]
    
    def list_tools(self) -> List[Dict[str, Any]]:
        """
        List all available MCP tools.
        
        Returns:
            List of tool definitions.
        """
        return self.tools
    
    def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Call an MCP tool by name with arguments.
        
        Args:
            tool_name: Name of the tool to call.
            arguments: Dictionary of tool arguments.
            
        Returns:
            Dictionary with 'content' and 'isError' keys.
        """
        try:
            if tool_name == "list_events":
                result = self.client.list_events(
                    start_date=arguments.get("start_date"),
                    end_date=arguments.get("end_date")
                )
                return {
                    "content": json.dumps(result, indent=2),
                    "isError": False
                }
            
            elif tool_name == "get_event_details":
                result = self.client.get_event_details(
                    event_id=arguments.get("event_id")
                )
                if result is None:
                    return {
                        "content": json.dumps({"error": "Event not found"}),
                        "isError": True
                    }
                return {
                    "content": json.dumps(result, indent=2),
                    "isError": False
                }
            
            elif tool_name == "search_events":
                result = self.client.search_events(
                    keyword=arguments.get("keyword")
                )
                return {
                    "content": json.dumps(result, indent=2),
                    "isError": False
                }
            
            elif tool_name == "create_event":
                result = self.client.create_event(
                    title=arguments.get("title"),
                    date=arguments.get("date"),
                    start_time=arguments.get("start_time"),
                    end_time=arguments.get("end_time"),
                    description=arguments.get("description", ""),
                    location=arguments.get("location", "")
                )
                
                if result["success"]:
                    return {
                        "content": json.dumps(result, indent=2),
                        "isError": False
                    }
                else:
                    return {
                        "content": json.dumps(result, indent=2),
                        "isError": True
                    }
            
            else:
                return {
                    "content": json.dumps({"error": f"Unknown tool: {tool_name}"}),
                    "isError": True
                }
        
        except Exception as e:
            return {
                "content": json.dumps({"error": str(e)}),
                "isError": True
            }
    
    def get_tool_by_name(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """
        Get tool definition by name.
        
        Args:
            tool_name: Name of the tool.
            
        Returns:
            Tool definition or None if not found.
        """
        for tool in self.tools:
            if tool["name"] == tool_name:
                return tool
        return None

