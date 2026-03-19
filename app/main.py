"""
Main application entry point for the agentic calendar RAG system.
"""

import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv not installed, skip .env loading

from rag.retriever import DocumentRetriever
from mcp.google_calendar_server import GoogleCalendarMCPServer
from agent.answer_generator import AnswerGenerator
from agent.evaluator import Evaluator


def main():
    """Main application function."""
    print("=" * 60)
    print("Agentic Calendar RAG System")
    print("=" * 60)
    print()
    
    # Initialize components
    print("Initializing system components...")
    
    # Get paths from environment or use defaults
    # Use relative path for cross-platform compatibility
    default_docs_path = os.path.join(Path(__file__).parent.parent, "data", "docs")
    docs_path = os.getenv("DOCS_PATH", default_docs_path)
    credentials_path = os.getenv("GOOGLE_CREDENTIALS_PATH", "credentials.json")
    
    # Initialize RAG retriever
    print("Setting up RAG system...")
    retriever = DocumentRetriever(docs_path=docs_path)
    retriever.initialize()
    
    # Initialize MCP server
    print("Setting up Google Calendar MCP server...")
    try:
        mcp_server = GoogleCalendarMCPServer(credentials_path=credentials_path)
        print("MCP server initialized successfully")
    except FileNotFoundError as e:
        print(f"Warning: {e}")
        print("Calendar functionality will be limited without credentials.json")
        mcp_server = None
    except Exception as e:
        print(f"Warning: Error initializing MCP server: {e}")
        mcp_server = None
    
    # Initialize answer generator
    print("Initializing answer generator...")
    answer_generator = AnswerGenerator(
        retriever=retriever,
        mcp_server=mcp_server
    )
    
    # Initialize evaluator
    print("Initializing evaluator...")
    evaluator = Evaluator()
    
    print()
    print("System ready!")
    print("=" * 60)
    print()
    
    # Interactive loop
    while True:
        try:
            query = input("Enter your query (or 'quit' to exit): ").strip()
            
            if query.lower() in ['quit', 'exit', 'q']:
                print("Goodbye!")
                break
            
            if not query:
                continue
            
            print()
            print("Processing query...")
            print("-" * 60)
            
            # Generate answer
            result = answer_generator.generate_answer(query)
            
            # Display answer
            print("Answer:")
            print(result['answer'])
            print()
            
            # Evaluate answer
            print("Evaluating answer...")
            evaluation = evaluator.evaluate(
                query=query,
                answer=result['answer'],
                rag_context=result.get('raw_context', ''),
                sources=result.get('sources', []),
                tools_used=result.get('tools_used', []),
                mcp_results=result.get('mcp_results', {})
            )
            
            # Display evaluation
            print("Evaluation Result:")
            print(f"  Result: {evaluation['result']}")
            print(f"  Confidence Score: {evaluation['confidence_score']}")
            print()
            print("Evaluation Details:")
            print(evaluation['explanation'])
            print()
            
            if evaluation['references']:
                print("References:")
                for ref in evaluation['references']:
                    print(f"  - {ref}")
                print()
            
            print("=" * 60)
            print()
            
        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()
            print()


if __name__ == "__main__":
    main()

