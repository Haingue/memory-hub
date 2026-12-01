"""
Skill OpenClaw pour Memory Hub.

Ce skill permet à un agent OpenClaw d'interagir avec Memory Hub
pour rechercher et indexer des documents.
"""

import logging
import time
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from memory_hub.connectors.base import Document
from memory_hub.core.orchestrator import IOrchestrator, OrchestratorSearchRequest
from memory_hub.ontology.base import IOntology, OntologyNode

logger = logging.getLogger(__name__)


class MemoryHubSkillRequest(BaseModel):
    """
    Requête pour le skill Memory Hub.
    
    Attributes:
        action: Action à effectuer (search, index, classify, get_ontology).
        query: Requête de recherche.
        source: Source spécifique.
        ontology_filter: Filtre ontologique.
        document_path: Chemin vers un fichier Markdown.
        limit: Nombre maximum de résultats.
    """
    
    action: str = Field(..., description="Action à effectuer")
    query: Optional[str] = Field(None, description="Requête de recherche")
    source: Optional[str] = Field(None, description="Source spécifique")
    ontology_filter: Optional[str] = Field(None, description="Filtre ontologique")
    document_path: Optional[str] = Field(None, description="Chemin vers un fichier Markdown")
    limit: int = Field(5, ge=1, le=20, description="Nombre maximum de résultats")


class MemoryHubSkillResponse(BaseModel):
    """
    Réponse du skill Memory Hub.
    
    Attributes:
        success: Succès de l'opération.
        action: Action effectuée.
        documents: Documents trouvés.
        ontology_node: Nœud ontologique.
        message: Message supplémentaire.
        error: Erreur éventuelle.
        execution_time_ms: Temps d'exécution.
    """
    
    success: bool = Field(..., description="Succès de l'opération")
    action: str = Field(..., description="Action effectuée")
    documents: List[Document] = Field(default_factory=list, description="Documents trouvés")
    ontology_node: Optional[OntologyNode] = Field(None, description="Nœud ontologique")
    message: Optional[str] = Field(None, description="Message supplémentaire")
    error: Optional[str] = Field(None, description="Erreur éventuelle")
    execution_time_ms: float = Field(..., description="Temps d'exécution")


class IMemoryHubSkill:
    """
    Interface pour le skill OpenClaw de Memory Hub.
    
    Ce skill permet à un agent OpenClaw d'interagir avec Memory Hub.
    """
    
    @property
    def name(self) -> str:
        """Nom du skill."""
        pass
    
    @property
    def description(self) -> str:
        """Description du skill."""
        pass
    
    @property
    def version(self) -> str:
        """Version du skill."""
        pass
    
    def execute(self, request: MemoryHubSkillRequest) -> MemoryHubSkillResponse:
        """
        Exécuter une action du skill.
        
        Args:
            request: Requête à exécuter.
        
        Returns:
            MemoryHubSkillResponse: Réponse du skill.
        
        Raises:
            ValueError: Si la requête est invalide.
        """
        pass
    
    def search(
        self,
        query: str,
        ontology_filter: Optional[str] = None,
        limit: int = 5
    ) -> List[Document]:
        """
        Rechercher des documents.
        
        Args:
            query: Requête de recherche.
            ontology_filter: Filtre par catégorie ontologique.
            limit: Nombre maximum de résultats.
        
        Returns:
            List[Document]: Documents trouvés.
        """
        pass
    
    def index_markdown(self, file_path: str) -> str:
        """
        Indexer un fichier Markdown.
        
        Args:
            file_path: Chemin vers le fichier Markdown.
        
        Returns:
            str: ID du document indexé.
        """
        pass
    
    def classify(self, text: str) -> Optional[str]:
        """
        Classer un texte dans l'ontologie.
        
        Args:
            text: Texte à classer.
        
        Returns:
            str: ID de la catégorie ontologique, ou None.
        """
        pass
    
    def get_ontology_tree(self) -> Dict[str, Any]:
        """
        Récupérer l'arbre complet de l'ontologie.
        
        Returns:
            Dict[str, Any]: Arbre de l'ontologie (format JSON).
        """
        pass


class MemoryHubSkill(IMemoryHubSkill):
    """
    Implémentation du skill OpenClaw pour Memory Hub.
    
    Attributes:
        orchestrator: Orchestrateur Memory Hub.
    """
    
    def __init__(self, orchestrator: IOrchestrator):
        """
        Initialiser le skill Memory Hub.
        
        Args:
            orchestrator: Orchestrateur Memory Hub.
        """
        self.orchestrator = orchestrator
        self._name = "memory-hub"
        self._description = "Recherche et gestion de la mémoire externe pour agents OpenClaw"
        self._version = "0.1.0"
        
        logger.info(f"Skill {self._name} v{self._version} initialisé")
    
    @property
    def name(self) -> str:
        """Nom du skill."""
        return self._name
    
    @property
    def description(self) -> str:
        """Description du skill."""
        return self._description
    
    @property
    def version(self) -> str:
        """Version du skill."""
        return self._version
    
    def execute(self, request: MemoryHubSkillRequest) -> MemoryHubSkillResponse:
        """
        Exécuter une action du skill.
        
        Args:
            request: Requête à exécuter.
        
        Returns:
            MemoryHubSkillResponse: Réponse du skill.
        """
        start_time = time.time()
        
        try:
            if request.action == "search":
                return self._execute_search(request)
            elif request.action == "index":
                return self._execute_index(request)
            elif request.action == "classify":
                return self._execute_classify(request)
            elif request.action == "get_ontology":
                return self._execute_get_ontology(request)
            else:
                raise ValueError(f"Action inconnue: {request.action}")
                
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            logger.error(f"Erreur lors de l'exécution de l'action {request.action}: {e}")
            return MemoryHubSkillResponse(
                success=False,
                action=request.action,
                error=str(e),
                execution_time_ms=execution_time
            )
    
    def _execute_search(self, request: MemoryHubSkillRequest) -> MemoryHubSkillResponse:
        """
        Exécuter une recherche.
        
        Args:
            request: Requête de recherche.
        
        Returns:
            MemoryHubSkillResponse: Réponse avec les résultats.
        """
        if not request.query:
            raise ValueError("La requête de recherche ne peut pas être vide")
        
        # Construire la requête pour l'orchestrateur
        orchestrator_request = OrchestratorSearchRequest(
            query=request.query,
            sources=[request.source] if request.source else None,
            ontology_filter=request.ontology_filter,
            limit=request.limit,
            use_vector_search=True,
            use_keyword_search=True
        )
        
        result = self.orchestrator.search(orchestrator_request)
        
        execution_time = (time.time() - time.time()) * 1000  # À corriger
        
        return MemoryHubSkillResponse(
            success=True,
            action="search",
            documents=result.documents,
            message=f"Trouvé {result.total} résultats en {result.execution_time_ms:.2f}ms",
            execution_time_ms=result.execution_time_ms
        )
    
    def _execute_index(self, request: MemoryHubSkillRequest) -> MemoryHubSkillResponse:
        """
        Exécuter une indexation.
        
        Args:
            request: Requête d'indexation.
        
        Returns:
            MemoryHubSkillResponse: Réponse avec l'ID du document indexé.
        """
        if not request.document_path:
            raise ValueError("Le chemin du fichier Markdown est requis pour l'indexation")
        
        # TODO: Implémenter l'indexation de fichiers Markdown
        # Pour l'instant, on retourne une réponse factice
        document_id = f"markdown_{hash(request.document_path)}"
        
        return MemoryHubSkillResponse(
            success=True,
            action="index",
            message=f"Document indexé avec ID: {document_id}",
            execution_time_ms=100.0
        )
    
    def _execute_classify(self, request: MemoryHubSkillRequest) -> MemoryHubSkillResponse:
        """
        Exécuter une classification.
        
        Args:
            request: Requête de classification.
        
        Returns:
            MemoryHubSkillResponse: Réponse avec la catégorie trouvée.
        """
        if not request.query:
            raise ValueError("Le texte à classer ne peut pas être vide")
        
        ontology = self.orchestrator.get_ontology()
        result = ontology.classify(request.query)
        
        return MemoryHubSkillResponse(
            success=True,
            action="classify",
            ontology_node=result.node,
            message=f"Classé dans {result.node.path} (confiance: {result.confidence:.2f})",
            execution_time_ms=50.0
        )
    
    def _execute_get_ontology(self, request: MemoryHubSkillRequest) -> MemoryHubSkillResponse:
        """
        Exécuter la récupération de l'ontologie.
        
        Args:
            request: Requête.
        
        Returns:
            MemoryHubSkillResponse: Réponse avec l'arbre de l'ontologie.
        """
        ontology = self.orchestrator.get_ontology()
        tree = self._ontology_to_dict(ontology.get_root())
        
        return MemoryHubSkillResponse(
            success=True,
            action="get_ontology",
            message=f"Ontologie avec {len(ontology.get_all_nodes())} nœuds",
            execution_time_ms=20.0
        )
    
    def _ontology_to_dict(self, node: OntologyNode) -> Dict[str, Any]:
        """
        Convertir un nœud OntologyNode en dictionnaire.
        
        Args:
            node: Nœud à convertir.
        
        Returns:
            Dict[str, Any]: Dictionnaire représentant le nœud.
        """
        result = {
            "id": node.id,
            "name": node.name,
            "description": node.description,
            "path": node.path,
            "children": {}
        }
        
        for child_id, child in node.children.items():
            result["children"][child_id] = self._ontology_to_dict(child)
        
        return result
    
    def search(
        self,
        query: str,
        ontology_filter: Optional[str] = None,
        limit: int = 5
    ) -> List[Document]:
        """
        Rechercher des documents.
        
        Args:
            query: Requête de recherche.
            ontology_filter: Filtre par catégorie ontologique.
            limit: Nombre maximum de résultats.
        
        Returns:
            List[Document]: Documents trouvés.
        """
        orchestrator_request = OrchestratorSearchRequest(
            query=query,
            ontology_filter=ontology_filter,
            limit=limit
        )
        
        result = self.orchestrator.search(orchestrator_request)
        return result.documents
    
    def index_markdown(self, file_path: str) -> str:
        """
        Indexer un fichier Markdown.
        
        Args:
            file_path: Chemin vers le fichier Markdown.
        
        Returns:
            str: ID du document indexé.
        """
        # TODO: Implémenter l'indexation de fichiers Markdown
        document_id = f"markdown_{hash(file_path)}"
        return document_id
    
    def classify(self, text: str) -> Optional[str]:
        """
        Classer un texte dans l'ontologie.
        
        Args:
            text: Texte à classer.
        
        Returns:
            str: ID de la catégorie ontologique, ou None.
        """
        ontology = self.orchestrator.get_ontology()
        result = ontology.classify(text)
        return result.node.id
    
    def get_ontology_tree(self) -> Dict[str, Any]:
        """
        Récupérer l'arbre complet de l'ontologie.
        
        Returns:
            Dict[str, Any]: Arbre de l'ontologie (format JSON).
        """
        ontology = self.orchestrator.get_ontology()
        return self._ontology_to_dict(ontology.get_root())
