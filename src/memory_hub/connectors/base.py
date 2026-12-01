"""
Interfaces de base pour les connecteurs de sources de connaissances.

Ce module définit les interfaces que tous les connecteurs doivent implémenter,
ainsi que les modèles de données communs.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class DocumentMetadata(BaseModel):
    """
    Métadonnées d'un document.
    
    Attributes:
        source: Source du document (ex: 'docmost', 'trilium', 'markdown').
        source_id: ID du document dans la source d'origine.
        created_at: Date de création du document.
        updated_at: Date de dernière mise à jour.
        author: Auteur du document.
        tags: Liste de tags associés au document.
        ontology_class: Catégorie ontologique (ex: '100.101').
        extra: Métadonnées supplémentaires spécifiques à la source.
    """
    
    source: str = Field(..., description="Source du document (ex: 'docmost', 'trilium')")
    source_id: str = Field(..., description="ID du document dans la source")
    created_at: Optional[datetime] = Field(None, description="Date de création")
    updated_at: Optional[datetime] = Field(None, description="Date de dernière mise à jour")
    author: Optional[str] = Field(None, description="Auteur du document")
    tags: List[str] = Field(default_factory=list, description="Tags du document")
    ontology_class: Optional[str] = Field(None, description="Catégorie ontologique (ex: '100.101')")
    extra: Dict[str, Any] = Field(default_factory=dict, description="Métadonnées supplémentaires")


class Document(BaseModel):
    """
    Représente un document récupéré d'une source de connaissances.
    
    Attributes:
        id: ID unique du document (généré par Memory Hub).
        title: Titre du document.
        content: Contenu du document (texte brut).
        url: URL du document dans la source (si disponible).
        metadata: Métadonnées du document.
    """
    
    id: str = Field(..., description="ID unique du document (généré par Memory Hub)")
    title: str = Field(..., description="Titre du document")
    content: str = Field(..., description="Contenu du document (texte brut)")
    url: Optional[str] = Field(None, description="URL du document dans la source")
    metadata: DocumentMetadata = Field(..., description="Métadonnées du document")
    
    @property
    def source(self) -> str:
        """Raccourci pour accéder à la source."""
        return self.metadata.source
    
    @property
    def source_id(self) -> str:
        """Raccourci pour accéder à l'ID source."""
        return self.metadata.source_id


class SearchResult(BaseModel):
    """
    Résultat d'une recherche.
    
    Attributes:
        documents: Liste des documents trouvés.
        total: Nombre total de résultats (peut être > len(documents)).
        query: Requête de recherche originale.
        source: Source de la recherche.
        execution_time_ms: Temps d'exécution en millisecondes.
    """
    
    documents: List[Document] = Field(..., description="Liste des documents trouvés")
    total: int = Field(..., description="Nombre total de résultats")
    query: str = Field(..., description="Requête de recherche originale")
    source: str = Field(..., description="Source de la recherche")
    execution_time_ms: float = Field(..., description="Temps d'exécution en millisecondes")


class IKnowledgeSource(ABC):
    """
    Interface pour toutes les sources de connaissances (Docmost, TriliumNext, Markdown, etc.).
    
    Chaque implémentation doit :
    1. Gérer la connexion à la source
    2. Implémenter les méthodes de recherche
    3. Retourner des objets `Document` valides
    4. Gérer les erreurs de manière transparente
    
    Example:
        ```python
        class DocmostConnector(IKnowledgeSource):
            def __init__(self, api_url: str, api_token: str):
                self.api_url = api_url
                self.api_token = api_token
            
            def search(self, query: str, limit: int = 10, offset: int = 0) -> SearchResult:
                # Implémentation spécifique à Docmost
                ...
        ```
    """
    
    @abstractmethod
    def search(
        self,
        query: str,
        limit: int = 10,
        offset: int = 0
    ) -> SearchResult:
        """
        Rechercher des documents dans la source.
        
        Args:
            query: Requête de recherche (texte libre).
            limit: Nombre maximum de résultats à retourner.
            offset: Décalage pour la pagination.
        
        Returns:
            SearchResult: Résultat de la recherche avec les documents trouvés.
        
        Raises:
            ConnectionError: Si la connexion à la source échoue.
            TimeoutError: Si la requête dépasse le timeout (10s par défaut).
            ValueError: Si la requête est invalide.
        """
        pass
    
    @abstractmethod
    def get_by_id(self, doc_id: str) -> Optional[Document]:
        """
        Récupérer un document par son ID dans la source.
        
        Args:
            doc_id: ID du document dans la source (pas l'ID Memory Hub).
        
        Returns:
            Document: Le document trouvé, ou None s'il n'existe pas.
        
        Raises:
            ConnectionError: Si la connexion à la source échoue.
        """
        pass
    
    @abstractmethod
    def list_all(
        self,
        limit: Optional[int] = None,
        offset: int = 0
    ) -> SearchResult:
        """
        Lister tous les documents de la source.
        
        Attention: Cette méthode peut être lente et consommatrice en mémoire
        pour les grandes bases de données. Utiliser avec précaution.
        
        Args:
            limit: Nombre maximum de documents à retourner (None = tous).
            offset: Décalage pour la pagination.
        
        Returns:
            SearchResult: Résultat avec tous les documents.
        
        Raises:
            ConnectionError: Si la connexion à la source échoue.
        """
        pass
    
    @abstractmethod
    def get_metadata(self) -> Dict[str, Any]:
        """
        Récupérer les métadonnées de la source (nom, version, etc.).
        
        Returns:
            Dict[str, Any]: Métadonnées de la source.
        """
        pass
    
    @abstractmethod
    def health_check(self) -> bool:
        """
        Vérifier que la connexion à la source fonctionne.
        
        Returns:
            bool: True si la source est accessible, False sinon.
        """
        pass
