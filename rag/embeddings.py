"""
Embedding generation module for RAG system.
Uses sentence-transformers to generate embeddings for document chunks.
"""

from typing import List
import os
from sentence_transformers import SentenceTransformer


class EmbeddingGenerator:
    """Generates embeddings for text chunks using sentence-transformers."""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize the embedding generator.
        
        Args:
            model_name: Name of the sentence-transformer model to use.
                       Default is a lightweight, fast model.
        """
        self.model = SentenceTransformer(model_name)
        self.model_name = model_name
    
    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for a list of text chunks.
        
        Args:
            texts: List of text strings to embed.
            
        Returns:
            List of embedding vectors (each is a list of floats).
        """
        if not texts:
            return []
        
        embeddings = self.model.encode(
            texts,
            convert_to_numpy=True,
            show_progress_bar=False
        )
        
        return embeddings.tolist()
    
    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text string.
        
        Args:
            text: Text string to embed.
            
        Returns:
            Embedding vector as a list of floats.
        """
        embedding = self.model.encode(
            text,
            convert_to_numpy=True,
            show_progress_bar=False
        )
        
        return embedding.tolist()
    
    def get_embedding_dimension(self) -> int:
        """
        Get the dimension of embeddings produced by this model.
        
        Returns:
            Dimension of the embedding vectors.
        """
        # Test with a dummy string to get dimension
        test_embedding = self.generate_embedding("test")
        return len(test_embedding)

