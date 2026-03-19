"""
Self-evaluation module for the agentic AI system.
Evaluates generated answers for grounding, tool usage, and hallucination.
"""

from typing import Dict, List, Any, Optional
import json


class Evaluator:
    """Evaluates agent outputs for quality and correctness."""
    
    def __init__(self):
        """Initialize the evaluator."""
        pass
    
    def evaluate(
        self,
        query: str,
        answer: str,
        rag_context: str,
        sources: List[str],
        tools_used: List[str],
        mcp_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Evaluate the generated answer.
        
        Args:
            query: Original user query.
            answer: Generated answer.
            rag_context: Retrieved RAG context.
            sources: List of source documents.
            tools_used: List of MCP tools used.
            mcp_results: Results from MCP tool calls.
            
        Returns:
            Evaluation dictionary with confidence_score, explanation, references, and result.
        """
        # Check 1: Is answer grounded in retrieved documents?
        grounded_score = self._check_grounding(answer, rag_context, sources)
        
        # Check 2: Were correct MCP tools used?
        tool_score = self._check_tool_usage(query, tools_used, mcp_results)
        
        # Check 3: Was any fabricated information generated?
        hallucination_score = self._check_hallucination(answer, rag_context, mcp_results)
        
        # Calculate overall confidence score (0.0 to 1.0)
        confidence_score = (grounded_score + tool_score + hallucination_score) / 3.0
        
        # Determine if evaluation passes (threshold: 0.7)
        result = "PASS" if confidence_score >= 0.7 else "FAIL"
        
        # Build explanation
        explanation = self._build_explanation(
            grounded_score,
            tool_score,
            hallucination_score,
            confidence_score,
            sources,
            tools_used
        )
        
        # Extract references
        references = self._extract_references(sources, tools_used, mcp_results)
        
        return {
            "confidence_score": round(confidence_score, 2),
            "explanation": explanation,
            "references": references,
            "result": result
        }
    
    def _check_grounding(
        self,
        answer: str,
        rag_context: str,
        sources: List[str]
    ) -> float:
        """
        Check if answer is grounded in retrieved documents.
        
        Returns:
            Score between 0.0 and 1.0.
        """
        # If answer says "not found", check if that's correct
        if "Information not found in the knowledge base" in answer:
            if not rag_context and not sources:
                return 1.0  # Correctly identified no information
            else:
                return 0.0  # Incorrectly said not found when context exists
        
        # If no context was provided, answer should say "not found"
        if not rag_context and not sources:
            if "Information not found" in answer:
                return 1.0
            else:
                return 0.0  # Hallucinated answer without context
        
        # Check if answer references content from context
        if not rag_context:
            return 0.3  # Low score if no context but answer generated
        
        # Simple check: see if key phrases from context appear in answer
        context_lower = rag_context.lower()
        answer_lower = answer.lower()
        
        # Extract key words from context (simple heuristic)
        context_words = set(context_lower.split())
        answer_words = set(answer_lower.split())
        
        # Remove common stop words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'should', 'could', 'may', 'might', 'must', 'can', 'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me', 'him', 'her', 'us', 'them'}
        context_words = context_words - stop_words
        answer_words = answer_words - stop_words
        
        # Calculate overlap
        if len(context_words) == 0:
            return 0.5
        
        overlap = len(context_words & answer_words)
        overlap_ratio = overlap / len(context_words)
        
        # Score based on overlap (0.5 to 1.0 range)
        grounding_score = 0.5 + (overlap_ratio * 0.5)
        
        return min(grounding_score, 1.0)
    
    def _check_tool_usage(
        self,
        query: str,
        tools_used: List[str],
        mcp_results: Dict[str, Any]
    ) -> float:
        """
        Check if correct MCP tools were used.
        
        Returns:
            Score between 0.0 and 1.0.
        """
        query_lower = query.lower()
        
        # Determine which tools should have been used
        expected_tools = []
        
        if any(keyword in query_lower for keyword in ['list', 'show', 'get', 'meetings', 'events', 'calendar']):
            expected_tools.append('list_events')
        
        if 'search' in query_lower:
            expected_tools.append('search_events')
        
        if any(keyword in query_lower for keyword in ['create', 'schedule', 'add', 'book', 'make']):
            expected_tools.append('create_event')
        
        if 'detail' in query_lower or 'info' in query_lower:
            expected_tools.append('get_event_details')
        
        # If no tools expected and none used, that's correct
        if not expected_tools and not tools_used:
            return 1.0
        
        # If tools expected but none used, that's wrong
        if expected_tools and not tools_used:
            return 0.2
        
        # If tools used, check if they match expected
        if tools_used:
            # Check if any expected tool was used
            matches = sum(1 for tool in expected_tools if tool in tools_used)
            
            if matches > 0:
                # Check if tools executed successfully
                all_successful = True
                for tool in tools_used:
                    if tool in mcp_results:
                        if mcp_results[tool].get('isError', False):
                            all_successful = False
                            break
                
                if all_successful:
                    return 1.0
                else:
                    return 0.6  # Tools used but some failed
            else:
                return 0.3  # Wrong tools used
        
        return 0.5  # Neutral score
    
    def _check_hallucination(
        self,
        answer: str,
        rag_context: str,
        mcp_results: Dict[str, Any]
    ) -> float:
        """
        Check if answer contains fabricated information.
        
        Returns:
            Score between 0.0 and 1.0 (higher = less hallucination).
        """
        # If answer explicitly says "not found", that's good (no hallucination)
        if "Information not found in the knowledge base" in answer:
            if not rag_context and not mcp_results:
                return 1.0  # Correctly avoiding hallucination
            else:
                return 0.0  # Incorrectly saying not found
        
        # If no context but answer generated, likely hallucination
        if not rag_context and not mcp_results:
            if "Information not found" not in answer:
                return 0.0  # Hallucinated without context
            else:
                return 1.0  # Correctly said not found
        
        # Check for common hallucination patterns
        hallucination_phrases = [
            "I don't have access to",
            "I cannot access",
            "I'm unable to",
            "based on my knowledge",
            "from my understanding",
            "generally speaking",
            "typically",
            "usually"
        ]
        
        answer_lower = answer.lower()
        for phrase in hallucination_phrases:
            if phrase in answer_lower:
                return 0.3  # Possible hallucination indicator
        
        # If answer is very short and context exists, might be incomplete but not hallucinated
        if len(answer) < 20 and rag_context:
            return 0.7
        
        # If we have context and answer, assume it's grounded (basic check)
        if rag_context or mcp_results:
            return 0.9  # High confidence if context exists
        
        return 0.5  # Neutral
    
    def _build_explanation(
        self,
        grounded_score: float,
        tool_score: float,
        hallucination_score: float,
        confidence_score: float,
        sources: List[str],
        tools_used: List[str]
    ) -> str:
        """Build explanation text for the evaluation."""
        parts = []
        
        parts.append(f"Overall confidence: {confidence_score:.2f}")
        parts.append(f"")
        parts.append(f"Grounding check: {grounded_score:.2f} - Answer is {'well' if grounded_score >= 0.7 else 'poorly'} grounded in retrieved documents")
        parts.append(f"Tool usage check: {tool_score:.2f} - MCP tools were {'correctly' if tool_score >= 0.7 else 'incorrectly'} used")
        parts.append(f"Hallucination check: {hallucination_score:.2f} - {'No' if hallucination_score >= 0.7 else 'Possible'} fabricated information detected")
        
        if sources:
            parts.append(f"")
            parts.append(f"Sources referenced: {', '.join(sources)}")
        
        if tools_used:
            parts.append(f"")
            parts.append(f"Tools used: {', '.join(tools_used)}")
        
        return "\n".join(parts)
    
    def _extract_references(
        self,
        sources: List[str],
        tools_used: List[str],
        mcp_results: Dict[str, Any]
    ) -> List[str]:
        """Extract reference information."""
        references = []
        
        # Add document sources
        for source in sources:
            references.append(f"Document: {source}")
        
        # Add tool references
        for tool in tools_used:
            if tool in mcp_results:
                result = mcp_results[tool]
                if not result.get('isError', False):
                    references.append(f"MCP Tool: {tool} (successful)")
                else:
                    references.append(f"MCP Tool: {tool} (error)")
        
        return references


