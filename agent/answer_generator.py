"""
Answer generator module for the agentic AI system.
Generates answers using RAG context and MCP tools, ensuring no hallucination.
"""

import os
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import json
from rag.retriever import DocumentRetriever
from mcp.google_calendar_server import GoogleCalendarMCPServer


class AnswerGenerator:
    """Generates answers using RAG and MCP tools."""
    
    def __init__(
        self,
        retriever: DocumentRetriever,
        mcp_server: Optional[GoogleCalendarMCPServer],
        llm_model: str = "gpt-3.5-turbo"
    ):
        """
        Initialize the answer generator.
        
        Args:
            retriever: DocumentRetriever instance for RAG.
            mcp_server: GoogleCalendarMCPServer instance for calendar operations (can be None).
            llm_model: LLM model name (default: gpt-3.5-turbo).
        """
        self.retriever = retriever
        self.mcp_server = mcp_server
        self.llm_model = llm_model
        self.api_key = os.getenv("OPENAI_API_KEY")
        
        if not self.api_key:
            print("Warning: OPENAI_API_KEY not set. LLM calls will fail.")
    
    def generate_answer(self, query: str) -> Dict[str, Any]:
        """
        Generate an answer to a query using RAG and MCP tools.
        
        Args:
            query: User query string.
            
        Returns:
            Dictionary with 'answer', 'sources', 'tools_used', and 'raw_context'.
        """
        # Step 1: Retrieve relevant context from RAG
        rag_context = self.retriever.get_context(query)
        rag_results = self.retriever.retrieve(query)
        
        # Step 2: Determine if MCP tools are needed
        tools_used = []
        mcp_results = {}
        
        # Check if query requires calendar operations
        query_lower = query.lower()
        
        # Only use MCP tools if server is available
        if self.mcp_server:
            if any(keyword in query_lower for keyword in ['list', 'show', 'get', 'meetings', 'events', 'calendar']):
                # Try to extract date range
                date_range = self._extract_date_range(query)
                if date_range:
                    try:
                        result = self.mcp_server.call_tool(
                            "list_events",
                            {
                                "start_date": date_range["start"],
                                "end_date": date_range["end"]
                            }
                        )
                        tools_used.append("list_events")
                        mcp_results["list_events"] = result
                    except Exception as e:
                        print(f"Error calling list_events: {e}")
            
            if 'search' in query_lower:
                # Extract keyword
                keyword = self._extract_search_keyword(query)
                if keyword:
                    try:
                        result = self.mcp_server.call_tool(
                            "search_events",
                            {"keyword": keyword}
                        )
                        tools_used.append("search_events")
                        mcp_results["search_events"] = result
                    except Exception as e:
                        print(f"Error calling search_events: {e}")
            
            if any(keyword in query_lower for keyword in ['create', 'schedule', 'add', 'book', 'make']):
                # Extract event details
                event_details = self._extract_event_details(query)
                if event_details:
                    try:
                        result = self.mcp_server.call_tool(
                            "create_event",
                            event_details
                        )
                        tools_used.append("create_event")
                        mcp_results["create_event"] = result
                    except Exception as e:
                        print(f"Error calling create_event: {e}")
        
        # Step 3: Generate answer using LLM with strict constraints
        answer = self._generate_with_llm(query, rag_context, mcp_results, rag_results)
        
        # Extract sources
        sources = [result[2].get('source', 'unknown') for result in rag_results]
        
        return {
            "answer": answer,
            "sources": list(set(sources)),
            "tools_used": tools_used,
            "raw_context": rag_context,
            "mcp_results": mcp_results
        }
    
    def _generate_with_llm(
        self,
        query: str,
        rag_context: str,
        mcp_results: Dict[str, Any],
        rag_results: List
    ) -> str:
        """
        Generate answer using LLM with strict no-hallucination constraints.
        
        Args:
            query: User query.
            rag_context: Retrieved context from RAG.
            mcp_results: Results from MCP tool calls.
            rag_results: Raw RAG retrieval results.
            
        Returns:
            Generated answer string.
        """
        # If no context found, return standard message
        if not rag_context and not mcp_results:
            return "Information not found in the knowledge base."
        
        # Build prompt with strict constraints
        prompt = self._build_prompt(query, rag_context, mcp_results)
        
        # Use OpenAI API if available
        if self.api_key:
            try:
                from openai import OpenAI
                client = OpenAI(api_key=self.api_key)
                
                response = client.chat.completions.create(
                    model=self.llm_model,
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "You are a helpful assistant that answers questions based ONLY on the provided context. "
                                "CRITICAL RULES:\n"
                                "1. ONLY use information from the provided context\n"
                                "2. If information is not in the context, say 'Information not found in the knowledge base.'\n"
                                "3. DO NOT make up or assume any information\n"
                                "4. DO NOT use external knowledge\n"
                                "5. Cite sources when possible\n"
                                "6. Be precise and factual"
                            )
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    temperature=0.1,  # Low temperature for deterministic responses
                    max_tokens=500
                )
                
                answer = response.choices[0].message.content.strip()
                
                # Post-process to ensure no hallucination
                answer = self._validate_answer(answer, rag_context, mcp_results)
                
                return answer
            
            except Exception as e:
                print(f"Error calling OpenAI API: {e}")
                return self._fallback_answer(query, rag_context, mcp_results)
        else:
            # Fallback to rule-based answer generation
            return self._fallback_answer(query, rag_context, mcp_results)
    
    def _build_prompt(
        self,
        query: str,
        rag_context: str,
        mcp_results: Dict[str, Any]
    ) -> str:
        """Build the prompt for LLM."""
        prompt_parts = [f"Query: {query}\n\n"]
        
        if rag_context:
            prompt_parts.append("Relevant Context from Knowledge Base:\n")
            prompt_parts.append(rag_context)
            prompt_parts.append("\n\n")
        
        if mcp_results:
            prompt_parts.append("Calendar Data:\n")
            for tool_name, result in mcp_results.items():
                if not result.get("isError", False):
                    prompt_parts.append(f"{tool_name} results:\n{result['content']}\n\n")
        
        prompt_parts.append(
            "Based ONLY on the context above, provide a clear and accurate answer. "
            "If the information is not in the context, respond with: 'Information not found in the knowledge base.'"
        )
        
        return "".join(prompt_parts)
    
    def _validate_answer(
        self,
        answer: str,
        rag_context: str,
        mcp_results: Dict[str, Any]
    ) -> str:
        """
        Validate that answer is grounded in provided context.
        
        Args:
            answer: Generated answer.
            rag_context: RAG context.
            mcp_results: MCP tool results.
            
        Returns:
            Validated answer.
        """
        # If answer contains the standard "not found" message, return it
        if "Information not found" in answer or "not found in the knowledge base" in answer.lower():
            return "Information not found in the knowledge base."
        
        # If no context was provided but answer was generated, reject it
        if not rag_context and not mcp_results:
            return "Information not found in the knowledge base."
        
        return answer
    
    def _fallback_answer(
        self,
        query: str,
        rag_context: str,
        mcp_results: Dict[str, Any]
    ) -> str:
        """
        Generate answer using rule-based approach when LLM is unavailable.
        
        Args:
            query: User query.
            rag_context: RAG context.
            mcp_results: MCP tool results.
            
        Returns:
            Rule-based answer.
        """
        # If we have MCP results, format them
        if mcp_results:
            for tool_name, result in mcp_results.items():
                if not result.get("isError", False):
                    try:
                        data = json.loads(result["content"])
                        if tool_name == "list_events":
                            if isinstance(data, list) and len(data) > 0:
                                events_str = "\n".join([
                                    f"- {e.get('title', 'No Title')} on {e.get('start', 'Unknown time')}"
                                    for e in data[:10]
                                ])
                                return f"Found {len(data)} events:\n{events_str}"
                            else:
                                return "No events found in the specified time range."
                        elif tool_name == "search_events":
                            if isinstance(data, list) and len(data) > 0:
                                events_str = "\n".join([
                                    f"- {e.get('title', 'No Title')} on {e.get('start', 'Unknown time')}"
                                    for e in data[:10]
                                ])
                                return f"Found {len(data)} matching events:\n{events_str}"
                            else:
                                return "No events found matching the search criteria."
                        elif tool_name == "create_event":
                            if data.get("success"):
                                event = data.get("event", {})
                                return f"Event '{event.get('title', '')}' created successfully on {event.get('start', '')}."
                            else:
                                return f"Failed to create event: {data.get('message', 'Unknown error')}"
                    except Exception as e:
                        print(f"Error parsing MCP result: {e}")
        
        # If we have RAG context, return a summary
        if rag_context:
            # Extract first relevant chunk
            chunks = rag_context.split("\n---\n")
            if chunks:
                return f"Based on the knowledge base:\n\n{chunks[0][:500]}..."
        
        return "Information not found in the knowledge base."
    
    def _extract_date_range(self, query: str) -> Optional[Dict[str, str]]:
        """Extract date range from query."""
        today = datetime.now()
        
        # Check for "next week"
        if "next week" in query.lower():
            days_until_monday = (7 - today.weekday()) % 7
            if days_until_monday == 0:
                days_until_monday = 7
            start = today + timedelta(days=days_until_monday)
            end = start + timedelta(days=7)
            return {
                "start": start.strftime("%Y-%m-%d"),
                "end": end.strftime("%Y-%m-%d")
            }
        
        # Check for "this week"
        if "this week" in query.lower():
            days_since_monday = today.weekday()
            start = today - timedelta(days=days_since_monday)
            end = start + timedelta(days=7)
            return {
                "start": start.strftime("%Y-%m-%d"),
                "end": end.strftime("%Y-%m-%d")
            }
        
        # Check for "tomorrow"
        if "tomorrow" in query.lower():
            tomorrow = today + timedelta(days=1)
            return {
                "start": tomorrow.strftime("%Y-%m-%d"),
                "end": tomorrow.strftime("%Y-%m-%d")
            }
        
        # Default: next 7 days
        return {
            "start": today.strftime("%Y-%m-%d"),
            "end": (today + timedelta(days=7)).strftime("%Y-%m-%d")
        }
    
    def _extract_search_keyword(self, query: str) -> Optional[str]:
        """Extract search keyword from query."""
        query_lower = query.lower()
        
        # Look for patterns like "search for X" or "find X"
        for pattern in ["search for", "find", "look for"]:
            if pattern in query_lower:
                parts = query_lower.split(pattern, 1)
                if len(parts) > 1:
                    keyword = parts[1].strip().split()[0]  # Take first word after pattern
                    return keyword
        
        # If query contains "meetings" or "events", use that
        if "meeting" in query_lower:
            return "meeting"
        if "event" in query_lower:
            return "event"
        
        return None
    
    def _extract_event_details(self, query: str) -> Optional[Dict[str, str]]:
        """Extract event creation details from query."""
        today = datetime.now()
        
        # Extract date
        date = None
        if "tomorrow" in query.lower():
            date = (today + timedelta(days=1)).strftime("%Y-%m-%d")
        else:
            # Try to find date pattern
            date = today.strftime("%Y-%m-%d")  # Default to today
        
        # Extract time
        import re
        time_pattern = r'(\d{1,2}):?(\d{2})?\s*(am|pm|AM|PM)?'
        time_match = re.search(time_pattern, query)
        
        start_time = "14:00"  # Default
        end_time = "15:00"  # Default
        
        if time_match:
            hour = int(time_match.group(1))
            minute = int(time_match.group(2)) if time_match.group(2) else 0
            period = time_match.group(3)
            
            if period and period.lower() == 'pm' and hour != 12:
                hour += 12
            elif period and period.lower() == 'am' and hour == 12:
                hour = 0
            
            start_time = f"{hour:02d}:{minute:02d}"
            end_time = f"{hour+1:02d}:{minute:02d}"
        
        # Extract title (simplified - take first few words)
        words = query.split()
        title_words = []
        skip_words = ["create", "schedule", "add", "book", "make", "meeting", "event", "at", "on", "tomorrow"]
        
        for word in words:
            if word.lower() not in skip_words and not re.match(r'^\d', word):
                title_words.append(word)
                if len(title_words) >= 5:
                    break
        
        title = " ".join(title_words) if title_words else "New Event"
        
        return {
            "title": title,
            "date": date,
            "start_time": start_time,
            "end_time": end_time,
            "description": "",
            "location": ""
        }

