"""
Retriever module for RAG system.
Handles document loading, chunking, and retrieval of relevant context.
"""

import os
from typing import List, Tuple, Optional
from pathlib import Path
from rag.embeddings import EmbeddingGenerator
from rag.vector_store import FAISSVectorStore


class DocumentRetriever:
    """Retrieves relevant document chunks using RAG."""
    
    def __init__(
        self,
        docs_path: str = "/data/docs",
        chunk_size: int = 200,
        chunk_overlap: int = 50,
        top_k: int = 5
    ):
        """
        Initialize the document retriever.
        
        Args:
            docs_path: Path to directory containing documents.
            chunk_size: Size of text chunks in characters.
            chunk_overlap: Overlap between chunks in characters.
            top_k: Number of top chunks to retrieve.
        """
        self.docs_path = docs_path
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.top_k = top_k
        
        self.embedding_generator = EmbeddingGenerator()
        self.vector_store = FAISSVectorStore(
            dimension=self.embedding_generator.get_embedding_dimension()
        )
        
        self._initialized = False
    
    def _load_documents(self) -> List[Tuple[str, str]]:
        """
        Load all documents from the docs directory.
        
        Returns:
            List of tuples (filename, content) for each document.
        """
        documents = []
        docs_dir = Path(self.docs_path)
        
        if not docs_dir.exists():
            raise FileNotFoundError(f"Documents directory not found: {self.docs_path}")
        
        for file_path in docs_dir.glob("*.txt"):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    documents.append((file_path.name, content))
            except Exception as e:
                print(f"Error loading {file_path}: {e}")
        
        return documents
    
    def _chunk_text(self, text: str, source: str) -> List[Tuple[str, dict]]:
        """
        Split text into overlapping chunks.
        
        Args:
            text: Text to chunk.
            source: Source filename for metadata.
            
        Returns:
            List of tuples (chunk_text, metadata).
        """
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + self.chunk_size
            chunk = text[start:end]
            
            # Skip empty chunks
            if chunk.strip():
                metadata = {
                    'source': source,
                    'start': start,
                    'end': end
                }
                chunks.append((chunk, metadata))
            
            # Move start position with overlap
            start = end - self.chunk_overlap
        
        return chunks
    
    def initialize(self) -> None:
        """Initialize the vector store by loading and indexing documents."""
        if self._initialized:
            return
        
        print("Loading documents...")
        documents = self._load_documents()
        
        if not documents:
            print(f"Warning: No documents found in {self.docs_path}")
            return
        
        print(f"Found {len(documents)} documents")
        
        all_chunks = []
        all_metadata = []
        
        # Chunk all documents
        for filename, content in documents:
            chunks = self._chunk_text(content, filename)
            for chunk_text, metadata in chunks:
                all_chunks.append(chunk_text)
                all_metadata.append(metadata)
        
        print(f"Created {len(all_chunks)} chunks")
        
        # Generate embeddings
        print("Generating embeddings...")
        embeddings = self.embedding_generator.generate_embeddings(all_chunks)
        
        # Add to vector store
        print("Indexing in vector store...")
        self.vector_store.add_embeddings(embeddings, all_chunks, all_metadata)
        
        print(f"Vector store initialized with {self.vector_store.get_size()} chunks")
        self._initialized = True
    
    def retrieve(self, query: str) -> List[Tuple[str, float, dict]]:
        """
        Retrieve relevant chunks for a query.
        
        Args:
            query: Query string.
            
        Returns:
            List of tuples (chunk_text, distance, metadata) sorted by relevance.
        """
        if not self._initialized:
            self.initialize()
        
        # Generate query embedding
        query_embedding = self.embedding_generator.generate_embedding(query)
        
        # Search vector store
        results = self.vector_store.search(query_embedding, top_k=self.top_k)
        
        return results
    
    def get_context(self, query: str) -> str:
        """
        Get formatted context string from retrieved chunks.
        
        Args:
            query: Query string.
            
        Returns:
            Formatted context string with retrieved chunks.
        """
        results = self.retrieve(query)
        
        if not results:
            return ""
        
        context_parts = []
        for i, (chunk, distance, metadata) in enumerate(results, 1):
            source = metadata.get('source', 'unknown')
            context_parts.append(f"[Source: {source}]\n{chunk}\n")
        
        return "\n---\n".join(context_parts)

