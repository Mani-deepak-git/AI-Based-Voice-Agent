"""
Vector store module using FAISS for efficient similarity search.
Stores document embeddings and enables fast retrieval of relevant chunks.
"""

import os
import pickle
from typing import List, Tuple, Optional
import numpy as np
import faiss


class FAISSVectorStore:
    """FAISS-based vector store for document embeddings."""
    
    def __init__(self, dimension: int = 384):
        """
        Initialize the FAISS vector store.
        
        Args:
            dimension: Dimension of the embedding vectors.
        """
        self.dimension = dimension
        self.index = faiss.IndexFlatL2(dimension)
        self.chunks: List[str] = []
        self.metadata: List[dict] = []
    
    def add_embeddings(
        self,
        embeddings: List[List[float]],
        chunks: List[str],
        metadata: Optional[List[dict]] = None
    ) -> None:
        """
        Add embeddings and associated chunks to the vector store.
        
        Args:
            embeddings: List of embedding vectors.
            chunks: List of text chunks corresponding to embeddings.
            metadata: Optional list of metadata dictionaries for each chunk.
        """
        if len(embeddings) != len(chunks):
            raise ValueError("Number of embeddings must match number of chunks")
        
        if metadata is None:
            metadata = [{}] * len(chunks)
        
        if len(metadata) != len(chunks):
            raise ValueError("Number of metadata entries must match number of chunks")
        
        # Convert to numpy array
        embeddings_array = np.array(embeddings, dtype=np.float32)
        
        # Add to FAISS index
        self.index.add(embeddings_array)
        
        # Store chunks and metadata
        self.chunks.extend(chunks)
        self.metadata.extend(metadata)
    
    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5
    ) -> List[Tuple[str, float, dict]]:
        """
        Search for the most similar chunks to the query embedding.
        
        Args:
            query_embedding: Embedding vector of the query.
            top_k: Number of top results to return.
            
        Returns:
            List of tuples (chunk_text, distance, metadata) sorted by similarity.
        """
        if self.index.ntotal == 0:
            return []
        
        # Convert query to numpy array
        query_array = np.array([query_embedding], dtype=np.float32)
        
        # Search in FAISS
        distances, indices = self.index.search(query_array, min(top_k, self.index.ntotal))
        
        results = []
        for i, (distance, idx) in enumerate(zip(distances[0], indices[0])):
            if idx < len(self.chunks):
                results.append((
                    self.chunks[idx],
                    float(distance),
                    self.metadata[idx]
                ))
        
        return results
    
    def save(self, filepath: str) -> None:
        """
        Save the vector store to disk.
        
        Args:
            filepath: Path to save the FAISS index.
        """
        # Save FAISS index
        faiss.write_index(self.index, filepath)
        
        # Save chunks and metadata
        data_filepath = filepath + ".data"
        with open(data_filepath, 'wb') as f:
            pickle.dump({
                'chunks': self.chunks,
                'metadata': self.metadata,
                'dimension': self.dimension
            }, f)
    
    def load(self, filepath: str) -> None:
        """
        Load the vector store from disk.
        
        Args:
            filepath: Path to load the FAISS index from.
        """
        # Load FAISS index
        self.index = faiss.read_index(filepath)
        
        # Load chunks and metadata
        data_filepath = filepath + ".data"
        with open(data_filepath, 'rb') as f:
            data = pickle.load(f)
            self.chunks = data['chunks']
            self.metadata = data['metadata']
            self.dimension = data['dimension']
    
    def get_size(self) -> int:
        """
        Get the number of chunks stored in the vector store.
        
        Returns:
            Number of chunks in the store.
        """
        return self.index.ntotal

