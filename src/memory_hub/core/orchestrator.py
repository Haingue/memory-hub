"""
Orchestrateur principal de Memory Hub.

L'orchestrateur est le point d'entrée unique pour toutes les opérations.
Il coordonne les connecteurs, l'indexeur et l'ontologie.
"""

import logging
import time
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from memory_hub.connectors.base import Document, IKnowledgeSource, SearchResult
from memory_hub.indexers.base import IIndexer, IndexedDocument, SearchRequest, VectorSearchResult
from memory_hub.ontology.base import IOntology, OntologyNode

logger = logging.getLogger(__name__)


class OrchestratorSearchRequest(BaseModel):
    """
    Requête de recherche pour l'orchestrateur.
    
    Attributes:
        query: Requête de recherche.
        sources: Sources à interroger (None = toutes).
        ontology_filter: Filtre par catégorie ontologique (ex: '100.101').
        limit: Nombre maximum de résultats.
        use_vector_search: Utiliser la recherche vectorielle (Qdrant).
        use_keyword_search: Utiliser la recherche par mots-clés.
    """
    
    query: str = Field(..., description="Requête de recherche")
    sources: Optional[List[str]] = Field(
        None,
        description="Sources à interroger (None = toutes)"
    )
    ontology_filter: Optional[str] = Field(
        None,
        description="Filtre par catégorie ontologique (ex: '100.101')"
    )
    limit: int = Field(10, ge=1, le=100, description="Nombre maximum de résultats")
    use_vector_search: bool = Field(
        True,
        description="Utiliser la recherche vectorielle (Qdrant)"
    )
    use_keyword_search: bool = Field(
        True,
        description="Utiliser la recherche par mots-clés"
    )


class OrchestratorSearchResult(BaseModel):
    """
    Résultat de recherche de l'orchestrateur.
    
    Attributes:
        documents: Documents trouvés.
        total: Nombre total de résultats.
        sources_queried: Sources interrogées.
        vector_results: Résultats de la recherche vectorielle.
        keyword_results: Résultats par source (recherche par mots-clés).
        execution_time_ms: Temps d'exécution total.
    """
    
    documents: List[Document] = Field(..., description="Documents trouvés")
    total: int = Field(..., description="Nombre total de résultats")
    sources_queried: List[str] = Field(..., description="Sources interrogées")
    vector_results: Optional[VectorSearchResult] = Field(
        None,
        description="Résultats de la recherche vectorielle"
    )
    keyword_results: Dict[str, SearchResult] = Field(
        default_factory=dict,
        description="Résultats par source (recherche par mots-clés)"
    )
    execution_time_ms: float = Field(..., description="Temps d'exécution total")


class IOrchestrator:
    """
    Interface pour l'orchestrateur principal de Memory Hub.
    
    L'orchestrateur est le point d'entrée unique pour toutes les opérations.
    Il coordonne les connecteurs, l'indexeur et l'ontologie.
    """
    
    def search(self, request: OrchestratorSearchRequest) -> OrchestratorSearchResult:
        """
        Effectuer une recherche dans les sources de connaissances.
        
        Args:
            request: Requête de recherche.
        
        Returns:
            OrchestratorSearchResult: Résultat de la recherche.
        
        Raises:
            ValueError: Si la requête est invalide.
        """
        pass
    
    def index_document(self, document: Document) -> str:
        """
        Indexer un document dans Qdrant.
        
        Args:
            document: Document à indexer.
        
        Returns:
            str: ID du document dans l'index.
        """
        pass
    
    def index_from_source(
        self,
        source: str,
        limit: Optional[int] = None
    ) -> int:
        """
        Indexer tous les documents d'une source.
        
        Args:
            source: Nom de la source ('docmost', 'trilium', etc.).
            limit: Nombre maximum de documents à indexer (None = tous).
        
        Returns:
            int: Nombre de documents indexés.
        """
        pass
    
    def get_ontology(self) -> IOntology:
        """
        Récupérer l'ontologie.
        
        Returns:
            IOntology: Instance de l'ontologie.
        """
        pass
    
    def classify_document(self, document: Document) -> Optional[str]:
        """
        Classer un document dans l'ontologie.
        
        Args:
            document: Document à classer.
        
        Returns:
            str: ID de la catégorie ontologique, ou None si non classable.
        """
        pass
    
    def get_sources(self) -> List[str]:
        """
        Récupérer la liste des sources disponibles.
        
        Returns:
            List[str]: Liste des noms des sources.
        """
        pass
    
    def health_check(self) -> Dict[str, bool]:
        """
        Vérifier l'état de santé de tous les composants.
        
        Returns:
            Dict[str, bool]: État de chaque composant (clé = nom, valeur = OK/KO).
        """
        pass


class Orchestrator(IOrchestrator):
    """
    Implémentation de l'orchestrateur principal.
    
    Attributes:
        sources: Dictionnaire des sources de connaissances (nom -> IKnowledgeSource).
        indexer: Indexeur vectoriel.
        ontology: Ontologie.
    """
    
    def __init__(
        self,
        sources: Dict[str, IKnowledgeSource],
        indexer: IIndexer,
        ontology: IOntology
    ):
        """
        Initialiser l'orchestrateur.
        
        Args:
            sources: Dictionnaire des sources de connaissances.
            indexer: Indexeur vectoriel.
            ontology: Ontologie.
        """
        self.sources = sources
        self.indexer = indexer
        self.ontology = ontology
        
        logger.info(
            f"Orchestrateur initialisé avec {len(sources)} sources, "
            f"indexeur {indexer.__class__.__name__}, "
            f"ontologie {ontology.__class__.__name__}"
        )
    
    def search(self, request: OrchestratorSearchRequest) -> OrchestratorSearchResult:
        """
        Effectuer une recherche dans les sources de connaissances.
        
        Args:
            request: Requête de recherche.
        
        Returns:
            OrchestratorSearchResult: Résultat de la recherche.
        """
        start_time = time.time()
        
        # Déterminer les sources à interroger
        sources_to_query = self._get_sources_to_query(request.sources)
        
        # Recherche par mots-clés
        keyword_results: Dict[str, SearchResult] = {}
        all_documents: List[Document] = []
        total_results = 0
        
        if request.use_keyword_search:
            for source_name in sources_to_query:
                try:
                    source = self.sources[source_name]
                    result = source.search(
                        query=request.query,
                        limit=request.limit
                    )
                    keyword_results[source_name] = result
                    all_documents.extend(result.documents)
                    total_results += result.total
                except Exception as e:
                    logger.error(
                        f"Erreur lors de la recherche dans {source_name}: {e}"
                    )
        
        # Recherche vectorielle
        vector_results: Optional[VectorSearchResult] = None
        if request.use_vector_search:
            try:
                # Appliquer le filtre ontologique si présent
                filters = {}
                if request.ontology_filter:
                    filters["ontology_class"] = request.ontology_filter
                
                search_request = SearchRequest(
                    query=request.query,
                    limit=request.limit,
                    filters=filters if filters else None
                )
                vector_results = self.indexer.search(search_request)
                
                # Ajouter les documents vectoriels aux résultats
                for idx, doc in enumerate(vector_results.documents):
                    # Convertir IndexedDocument en Document
                    document = self._indexed_to_document(doc)
                    if document not in all_documents:
                        all_documents.append(document)
                        total_results += 1
            except Exception as e:
                logger.error(f"Erreur lors de la recherche vectorielle: {e}")
        
        # Appliquer le filtre ontologique sur les résultats finaux
        if request.ontology_filter:
            all_documents = [
                doc for doc in all_documents
                if doc.metadata.ontology_class == request.ontology_filter
            ]
        
        # Limiter les résultats
        all_documents = all_documents[:request.limit]
        
        execution_time = (time.time() - start_time) * 1000
        
        return OrchestratorSearchResult(
            documents=all_documents,
            total=total_results,
            sources_queried=sources_to_query,
            vector_results=vector_results,
            keyword_results=keyword_results,
            execution_time_ms=execution_time
        )
    
    def _get_sources_to_query(
        self,
        requested_sources: Optional[List[str]]
    ) -> List[str]:
        """
        Déterminer les sources à interroger.
        
        Args:
            requested_sources: Liste des sources demandées (None = toutes).
        
        Returns:
            List[str]: Liste des noms des sources à interroger.
        """
        if requested_sources is None:
            return list(self.sources.keys())
        
        # Vérifier que les sources demandées existent
        available_sources = set(self.sources.keys())
        valid_sources = [
            source for source in requested_sources
            if source in available_sources
        ]
        
        if len(valid_sources) < len(requested_sources):
            invalid = set(requested_sources) - available_sources
            logger.warning(f"Sources invalides demandées: {invalid}")
        
        return valid_sources
    
    def _indexed_to_document(self, indexed_doc: IndexedDocument) -> Document:
        """
        Convertir un IndexedDocument en Document.
        
        Args:
            indexed_doc: Document indexé.
        
        Returns:
            Document: Document converti.
        """
        return Document(
            id=indexed_doc.document_id,
            title="",  # À améliorer: récupérer le titre depuis les métadonnées
            content="",  # À améliorer: récupérer le contenu
            url=None,
            metadata=indexed_doc.metadata
        )
    
    def index_document(self, document: Document) -> str:
        """
        Indexer un document dans Qdrant.
        
        Args:
            document: Document à indexer.
        
        Returns:
            str: ID du document dans l'index.
        """
        try:
            indexed = self.indexer.index_document(document)
            logger.info(f"Document {document.id} indexé avec ID {indexed.id}")
            return indexed.id
        except Exception as e:
            logger.error(f"Erreur lors de l'indexation du document {document.id}: {e}")
            raise
    
    def index_from_source(
        self,
        source: str,
        limit: Optional[int] = None
    ) -> int:
        """
        Indexer tous les documents d'une source.
        
        Args:
            source: Nom de la source ('docmost', 'trilium', etc.).
            limit: Nombre maximum de documents à indexer (None = tous).
        
        Returns:
            int: Nombre de documents indexés.
        """
        if source not in self.sources:
            raise ValueError(f"Source inconnue: {source}")
        
        source_connector = self.sources[source]
        count = 0
        
        try:
            # Récupérer tous les documents de la source
            result = source_connector.list_all(limit=limit)
            
            # Indexer chaque document
            for doc in result.documents:
                try:
                    self.index_document(doc)
                    count += 1
                except Exception as e:
                    logger.error(
                        f"Erreur lors de l'indexation du document {doc.id} "
                        f"de la source {source}: {e}"
                    )
            
            logger.info(f"{count} documents indexés depuis {source}")
            return count
            
        except Exception as e:
            logger.error(f"Erreur lors de la récupération des documents de {source}: {e}")
            return count
    
    def get_ontology(self) -> IOntology:
        """
        Récupérer l'ontologie.
        
        Returns:
            IOntology: Instance de l'ontologie.
        """
        return self.ontology
    
    def classify_document(self, document: Document) -> Optional[str]:
        """
        Classer un document dans l'ontologie.
        
        Args:
            document: Document à classer.
        
        Returns:
            str: ID de la catégorie ontologique, ou None si non classable.
        """
        try:
            # Utiliser le contenu du document pour la classification
            result = self.ontology.classify(document.content)
            return result.node.id
        except Exception as e:
            logger.error(f"Erreur lors de la classification du document {document.id}: {e}")
            return None
    
    def get_sources(self) -> List[str]:
        """
        Récupérer la liste des sources disponibles.
        
        Returns:
            List[str]: Liste des noms des sources.
        """
        return list(self.sources.keys())
    
    def health_check(self) -> Dict[str, bool]:
        """
        Vérifier l'état de santé de tous les composants.
        
        Returns:
            Dict[str, bool]: État de chaque composant (clé = nom, valeur = OK/KO).
        """
        health = {
            "indexer": self.indexer.health_check(),
            "ontology": True  # L'ontologie est toujours disponible (chargée en mémoire)
        }
        
        # Vérifier chaque source
        for name, source in self.sources.items():
            health[f"source_{name}"] = source.health_check()
        
        return health
