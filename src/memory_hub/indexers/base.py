"""
Interfaces de base pour les indexeurs vectoriels.

Ce module définit les interfaces que tous les indexeurs doivent implémenter,
ainsi que les modèles de données communs pour la recherche vectorielle.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from memory_hub.connectors.base import Document, DocumentMetadata


class IndexedDocument(BaseModel):
    """
    Représente un document indexé dans le système vectoriel.
    
    Attributes:
        id: ID unique dans l'index (généré par l'indexeur).
        document_id: ID du document original (Memory Hub).
        vector: Vecteur d'embedding du document.
        metadata: Métadonnées du document.
        indexed_at: Date d'indexation.
    """
    
    id: str = Field(..., description="ID unique dans l'index (généré par l'indexeur)")
    document_id: str = Field(..., description="ID du document original (Memory Hub)")
    vector: List[float] = Field(..., description="Vecteur d'embedding du document")
    metadata: DocumentMetadata = Field(..., description="Métadonnées du document")
    indexed_at: datetime = Field(..., description="Date d'indexation")


class SearchRequest(BaseModel):
    """
    Requête de recherche pour l'indexeur.
    
    Attributes:
        query: Requête de recherche (texte).
        limit: Nombre maximum de résultats.
        filters: Filtres à appliquer (ex: {'ontology_class': '100.101'}).
        include_metadata: Inclure les métadonnées dans les résultats.
    """
    
    query: str = Field(..., description="Requête de recherche (texte)")
    limit: int = Field(10, ge=1, le=100, description="Nombre maximum de résultats")
    filters: Optional[Dict[str, Any]] = Field(
        None,
        description="Filtres à appliquer (ex: {'ontology_class': '100.101'})"
    )
    include_metadata: bool = Field(
        True,
        description="Inclure les métadonnées dans les résultats"
    )


class VectorSearchResult(BaseModel):
    """
    Résultat d'une recherche vectorielle.
    
    Attributes:
        documents: Documents trouvés.
        scores: Scores de similarité (0-1).
        total: Nombre total de résultats.
        query_vector: Vecteur de la requête (pour débogage).
        execution_time_ms: Temps d'exécution.
    """
    
    documents: List[IndexedDocument] = Field(..., description="Documents trouvés")
    scores: List[float] = Field(..., description="Scores de similarité (0-1)")
    total: int = Field(..., description="Nombre total de résultats")
    query_vector: Optional[List[float]] = Field(
        None,
        description="Vecteur de la requête (pour débogage)"
    )
    execution_time_ms: float = Field(..., description="Temps d'exécution")


class IIndexer(ABC):
    """
    Interface pour les systèmes d'indexation vectorielle.
    
    Chaque implémentation doit :
    1. Gérer la connexion à la base vectorielle
    2. Implémenter l'indexation et la recherche
    3. Gérer les métadonnées et les filtres
    4. Optimiser les performances
    
    Example:
        ```python
        class QdrantIndexer(IIndexer):
            def __init__(self, host: str, port: int, collection_name: str):
                self.client = QdrantClient(host=host, port=port)
                self.collection_name = collection_name
            
            def initialize(self) -> None:
                # Créer la collection si elle n'existe pas
                ...
        ```
    """
    
    @abstractmethod
    def initialize(self) -> None:
        """
        Initialiser l'indexeur (créer la collection si elle n'existe pas).
        
        Raises:
            ConnectionError: Si la connexion à la base échoue.
        """
        pass
    
    @abstractmethod
    def index_document(self, document: Document) -> IndexedDocument:
        """
        Indexer un seul document.
        
        Args:
            document: Document à indexer.
        
        Returns:
            IndexedDocument: Document indexé avec son ID et vecteur.
        
        Raises:
            ValueError: Si le document est invalide.
            ConnectionError: Si la connexion à la base échoue.
        """
        pass
    
    @abstractmethod
    def index_documents(self, documents: List[Document]) -> List[IndexedDocument]:
        """
        Indexer plusieurs documents (optimisé pour les batches).
        
        Args:
            documents: Liste de documents à indexer.
        
        Returns:
            List[IndexedDocument]: Liste des documents indexés.
        
        Raises:
            ValueError: Si un document est invalide.
            ConnectionError: Si la connexion à la base échoue.
        """
        pass
    
    @abstractmethod
    def search(self, request: SearchRequest) -> VectorSearchResult:
        """
        Effectuer une recherche vectorielle.
        
        Args:
            request: Requête de recherche.
        
        Returns:
            VectorSearchResult: Résultat de la recherche.
        
        Raises:
            ConnectionError: Si la connexion à la base échoue.
        """
        pass
    
    @abstractmethod
    def get_by_id(self, index_id: str) -> Optional[IndexedDocument]:
        """
        Récupérer un document indexé par son ID.
        
        Args:
            index_id: ID du document dans l'index.
        
        Returns:
            IndexedDocument: Document trouvé, ou None.
        """
        pass
    
    @abstractmethod
    def delete(self, index_id: str) -> bool:
        """
        Supprimer un document de l'index.
        
        Args:
            index_id: ID du document à supprimer.
        
        Returns:
            bool: True si la suppression a réussi, False sinon.
        """
        pass
    
    @abstractmethod
    def delete_by_document_id(self, document_id: str) -> List[str]:
        """
        Supprimer tous les documents avec un ID Memory Hub donné.
        
        Args:
            document_id: ID Memory Hub du document.
        
        Returns:
            List[str]: Liste des IDs d'index supprimés.
        """
        pass
    
    @abstractmethod
    def clear(self) -> int:
        """
        Supprimer tous les documents de l'index.
        
        Returns:
            int: Nombre de documents supprimés.
        
        Raises:
            ConnectionError: Si la connexion à la base échoue.
        """
        pass
    
    @abstractmethod
    def get_stats(self) -> Dict[str, Any]:
        """
        Récupérer les statistiques de l'index.
        
        Returns:
            Dict[str, Any]: Statistiques (nombre de documents, taille, etc.).
        """
        pass
    
    @abstractmethod
    def health_check(self) -> bool:
        """
        Vérifier que la connexion à la base fonctionne.
        
        Returns:
            bool: True si la base est accessible, False sinon.
        """
        pass
