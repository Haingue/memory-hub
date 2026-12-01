# Contrats des Interfaces - Memory Hub

Ce document décrit les **interfaces (contrats)** que chaque composant de Memory Hub doit implémenter. Ces interfaces garantissent la **modularité** et permettent de **changer facilement les implémentations** sans modifier le code appelant.

---

## 📜 Règles générales

1. **Toutes les interfaces** doivent être définies dans un fichier `base.py` dans leur module respectif.
2. **Toutes les implémentations** doivent respecter le contrat de l'interface.
3. **Les types** doivent être explicitement définis (pas de `Any` sauf exception).
4. **Les docstrings** doivent documenter chaque méthode (format Google).
5. **Les exceptions** doivent être documentées avec `@raises`.

---

## 🔌 1. Connecteurs (Sources de connaissances)

### Localisation
- **Fichier** : `src/memory_hub/connectors/base.py`
- **Interface** : `IKnowledgeSource`

### Contrat

```python
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime

class DocumentMetadata(BaseModel):
    """Métadonnées d'un document."""
    
    source: str = Field(..., description="Source du document (ex: 'docmost', 'trilium')")
    source_id: str = Field(..., description="ID du document dans la source")
    created_at: Optional[datetime] = Field(None, description="Date de création")
    updated_at: Optional[datetime] = Field(None, description="Date de dernière mise à jour")
    author: Optional[str] = Field(None, description="Auteur du document")
    tags: List[str] = Field(default_factory=list, description="Tags du document")
    ontology_class: Optional[str] = Field(None, description="Catégorie ontologique (ex: '100.101')")
    extra: Dict[str, Any] = Field(default_factory=dict, description="Métadonnées supplémentaires")


class Document(BaseModel):
    """Représente un document récupéré d'une source de connaissances."""
    
    id: str = Field(..., description="ID unique du document (généré par Memory Hub)")
    title: str = Field(..., description="Titre du document")
    content: str = Field(..., description="Contenu du document (texte brut)")
    url: Optional[str] = Field(None, description="URL du document dans la source")
    metadata: DocumentMetadata = Field(..., description="Métadonnées du document")
    
    @property
    def source(self) -> str:
        """Raccourci pour accéder à la source."""
        return self.metadata.source


class SearchResult(BaseModel):
    """Résultat d'une recherche."""
    
    documents: List[Document] = Field(..., description="Liste des documents trouvés")
    total: int = Field(..., description="Nombre total de résultats (peut être > len(documents))")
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
```

### Implémentations attendues

| Classe | Fichier | Description |
|--------|---------|-------------|
| `DocmostConnector` | `src/memory_hub/connectors/docmost.py` | Connexion à l'API REST de Docmost |
| `TriliumConnector` | `src/memory_hub/connectors/trilium.py` | Connexion à l'API REST de TriliumNext |
| `MarkdownConnector` | `src/memory_hub/connectors/markdown.py` | Lecture des fichiers Markdown locaux |

---

## 🔍 2. Indexeurs

### Localisation
- **Fichier** : `src/memory_hub/indexers/base.py`
- **Interface** : `IIndexer`

### Contrat

```python
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from memory_hub.connectors.base import Document, DocumentMetadata

class IndexedDocument(BaseModel):
    """Représente un document indexé dans le système vectoriel."""
    
    id: str = Field(..., description="ID unique dans l'index (généré par l'indexeur)")
    document_id: str = Field(..., description="ID du document original (Memory Hub)")
    vector: List[float] = Field(..., description="Vecteur d'embedding du document")
    metadata: DocumentMetadata = Field(..., description="Métadonnées du document")
    indexed_at: datetime = Field(..., description="Date d'indexation")


class SearchRequest(BaseModel):
    """Requête de recherche pour l'indexeur."""
    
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
    """Résultat d'une recherche vectorielle."""
    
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
```

### Implémentations attendues

| Classe | Fichier | Description |
|--------|---------|-------------|
| `QdrantIndexer` | `src/memory_hub/indexers/qdrant.py` | Indexation avec Qdrant |

---

## 🌲 3. Ontologie

### Localisation
- **Fichier** : `src/memory_hub/ontology/base.py`
- **Interface** : `IOntology`

### Contrat

```python
from abc import ABC, abstractmethod
from typing import List, Optional, Dict
from pydantic import BaseModel, Field

class OntologyNode(BaseModel):
    """Représente un nœud dans l'ontologie."""
    
    id: str = Field(..., description="ID unique du nœud (ex: '100')")
    name: str = Field(..., description="Nom du nœud")
    description: Optional[str] = Field(None, description="Description du nœud")
    parent_id: Optional[str] = Field(None, description="ID du nœud parent")
    children: Dict[str, "OntologyNode"] = Field(
        default_factory=dict,
        description="Sous-nœuds (clé = ID, valeur = OntologyNode)"
    )
    
    @property
    def path(self) -> str:
        """Chemin complet du nœud (ex: '100.101.1011')."""
        if self.parent_id is None:
            return self.id
        # À implémenter: reconstruire le chemin depuis la racine
        return ""


class ClassificationResult(BaseModel):
    """Résultat d'une classification."""
    
    node: OntologyNode = Field(..., description="Nœud suggéré")
    confidence: float = Field(..., ge=0, le=1, description="Score de confiance (0-1)")
    alternatives: List[OntologyNode] = Field(
        default_factory=list,
        description="Autres nœuds possibles"
    )


class IOntology(ABC):
    """
    Interface pour le système d'ontologie.
    
    Chaque implémentation doit :
    1. Charger la structure de l'ontologie
    2. Permettre la navigation dans l'ontologie
    3. Classifier automatiquement les documents
    """
    
    @abstractmethod
    def get_root(self) -> OntologyNode:
        """
        Récupérer le nœud racine de l'ontologie.
        
        Returns:
            OntologyNode: Nœud racine.
        """
        pass
    
    @abstractmethod
    def get_node(self, node_id: str) -> Optional[OntologyNode]:
        """
        Récupérer un nœud par son ID.
        
        Args:
            node_id: ID du nœud (ex: '100.101').
        
        Returns:
            OntologyNode: Nœud trouvé, ou None.
        """
        pass
    
    @abstractmethod
    def get_node_by_path(self, path: str) -> Optional[OntologyNode]:
        """
        Récupérer un nœud par son chemin complet.
        
        Args:
            path: Chemin du nœud (ex: '100.101.1011').
        
        Returns:
            OntologyNode: Nœud trouvé, ou None.
        """
        pass
    
    @abstractmethod
    def get_children(self, node_id: str) -> List[OntologyNode]:
        """
        Récupérer les enfants d'un nœud.
        
        Args:
            node_id: ID du nœud parent.
        
        Returns:
            List[OntologyNode]: Liste des enfants.
        """
        pass
    
    @abstractmethod
    def get_ancestors(self, node_id: str) -> List[OntologyNode]:
        """
        Récupérer tous les ancêtres d'un nœud (du parent à la racine).
        
        Args:
            node_id: ID du nœud.
        
        Returns:
            List[OntologyNode]: Liste des ancêtres (ordre: parent -> racine).
        """
        pass
    
    @abstractmethod
    def search_nodes(self, query: str) -> List[OntologyNode]:
        """
        Rechercher des nœuds par nom ou description.
        
        Args:
            query: Terme de recherche.
        
        Returns:
            List[OntologyNode]: Nœuds correspondants.
        """
        pass
    
    @abstractmethod
    def classify(self, text: str) -> ClassificationResult:
        """
        Classer un texte dans l'ontologie.
        
        Args:
            text: Texte à classer.
        
        Returns:
            ClassificationResult: Résultat de la classification.
        
        Raises:
            ValueError: Si le texte est vide.
        """
        pass
    
    @abstractmethod
    def get_all_nodes(self) -> Dict[str, OntologyNode]:
        """
        Récupérer tous les nœuds de l'ontologie.
        
        Returns:
            Dict[str, OntologyNode]: Tous les nœuds (clé = ID).
        """
        pass
    
    @abstractmethod
    def validate_node(self, node_id: str) -> bool:
        """
        Vérifier qu'un nœud existe.
        
        Args:
            node_id: ID du nœud à valider.
        
        Returns:
            bool: True si le nœud existe, False sinon.
        """
        pass
```

### Implémentations attendues

| Classe | Fichier | Description |
|--------|---------|-------------|
| `YamlOntology` | `src/memory_hub/ontology/loader.py` | Charge l'ontologie depuis un fichier YAML |

---

## 🎭 4. Orchestrateur

### Localisation
- **Fichier** : `src/memory_hub/core/orchestrator.py`
- **Interface** : `IOrchestrator`

### Contrat

```python
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from memory_hub.connectors.base import Document, SearchResult
from memory_hub.indexers.base import VectorSearchResult, SearchRequest as IndexerSearchRequest
from memory_hub.ontology.base import OntologyNode, IOntology

class OrchestratorSearchRequest(BaseModel):
    """Requête de recherche pour l'orchestrateur."""
    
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
    """Résultat de recherche de l'orchestrateur."""
    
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


class IOrchestrator(ABC):
    """
    Interface pour l'orchestrateur principal de Memory Hub.
    
    L'orchestrateur est le point d'entrée unique pour toutes les opérations.
    Il coordonne les connecteurs, l'indexeur et l'ontologie.
    """
    
    @abstractmethod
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
    
    @abstractmethod
    def index_document(self, document: Document) -> str:
        """
        Indexer un document dans Qdrant.
        
        Args:
            document: Document à indexer.
        
        Returns:
            str: ID du document dans l'index.
        """
        pass
    
    @abstractmethod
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
    
    @abstractmethod
    def get_ontology(self) -> IOntology:
        """
        Récupérer l'ontologie.
        
        Returns:
            IOntology: Instance de l'ontologie.
        """
        pass
    
    @abstractmethod
    def classify_document(self, document: Document) -> Optional[str]:
        """
        Classer un document dans l'ontologie.
        
        Args:
            document: Document à classer.
        
        Returns:
            str: ID de la catégorie ontologique, ou None si non classable.
        """
        pass
    
    @abstractmethod
    def get_sources(self) -> List[str]:
        """
        Récupérer la liste des sources disponibles.
        
        Returns:
            List[str]: Liste des noms des sources.
        """
        pass
    
    @abstractmethod
    def health_check(self) -> Dict[str, bool]:
        """
        Vérifier l'état de santé de tous les composants.
        
        Returns:
            Dict[str, bool]: État de chaque composant (clé = nom, valeur = OK/KO).
        """
        pass
```

### Implémentations attendues

| Classe | Fichier | Description |
|--------|---------|-------------|
| `Orchestrator` | `src/memory_hub/core/orchestrator.py` | Orchestrateur principal |

---

## 🤖 5. Intégration OpenClaw

### Localisation
- **Fichier** : `src/memory_hub/openclaw/skill.py`
- **Interface** : `IMemoryHubSkill`

### Contrat

```python
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from memory_hub.connectors.base import Document
from memory_hub.ontology.base import OntologyNode

class MemoryHubSkillRequest(BaseModel):
    """Requête pour le skill Memory Hub."""
    
    action: str = Field(..., description="Action à effectuer (search, index, classify)")
    query: Optional[str] = Field(None, description="Requête de recherche")
    source: Optional[str] = Field(None, description="Source spécifique")
    ontology_filter: Optional[str] = Field(None, description="Filtre ontologique")
    document_path: Optional[str] = Field(None, description="Chemin vers un fichier Markdown")
    limit: int = Field(5, ge=1, le=20, description="Nombre maximum de résultats")


class MemoryHubSkillResponse(BaseModel):
    """Réponse du skill Memory Hub."""
    
    success: bool = Field(..., description="Succès de l'opération")
    action: str = Field(..., description="Action effectuée")
    documents: List[Document] = Field(default_factory=list, description="Documents trouvés")
    ontology_node: Optional[OntologyNode] = Field(None, description="Nœud ontologique")
    message: Optional[str] = Field(None, description="Message supplémentaire")
    error: Optional[str] = Field(None, description="Erreur éventuelle")
    execution_time_ms: float = Field(..., description="Temps d'exécution")


class IMemoryHubSkill(ABC):
    """
    Interface pour le skill OpenClaw de Memory Hub.
    
    Ce skill permet à un agent OpenClaw d'interagir avec Memory Hub.
    """
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Nom du skill."""
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """Description du skill."""
        pass
    
    @property
    @abstractmethod
    def version(self) -> str:
        """Version du skill."""
        pass
    
    @abstractmethod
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
    
    @abstractmethod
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
    
    @abstractmethod
    def index_markdown(self, file_path: str) -> str:
        """
        Indexer un fichier Markdown.
        
        Args:
            file_path: Chemin vers le fichier Markdown.
        
        Returns:
            str: ID du document indexé.
        """
        pass
    
    @abstractmethod
    def classify(self, text: str) -> Optional[str]:
        """
        Classer un texte dans l'ontologie.
        
        Args:
            text: Texte à classer.
        
        Returns:
            str: ID de la catégorie ontologique, ou None.
        """
        pass
    
    @abstractmethod
    def get_ontology_tree(self) -> Dict[str, Any]:
        """
        Récupérer l'arbre complet de l'ontologie.
        
        Returns:
            Dict[str, Any]: Arbre de l'ontologie (format JSON).
        """
        pass
```

### Implémentations attendues

| Classe | Fichier | Description |
|--------|---------|-------------|
| `MemoryHubSkill` | `src/memory_hub/openclaw/skill.py` | Skill OpenClaw pour Memory Hub |

---

## 📋 Résumé des fichiers à créer

| Module | Fichier | Interface | Implémentations |
|--------|---------|-----------|-----------------|
| Connecteurs | `src/memory_hub/connectors/base.py` | `IKnowledgeSource` | `DocmostConnector`, `TriliumConnector`, `MarkdownConnector` |
| Indexeurs | `src/memory_hub/indexers/base.py` | `IIndexer` | `QdrantIndexer` |
| Ontologie | `src/memory_hub/ontology/base.py` | `IOntology` | `YamlOntology` |
| Orchestrateur | `src/memory_hub/core/orchestrator.py` | `IOrchestrator` | `Orchestrator` |
| OpenClaw | `src/memory_hub/openclaw/skill.py` | `IMemoryHubSkill` | `MemoryHubSkill` |

---

## 🏷️ Bonnes pratiques

1. **Toujours typer** : Utiliser `typing` pour toutes les méthodes et variables.
2. **Documenter** : Ajouter des docstrings (format Google) à toutes les classes et méthodes.
3. **Valider** : Utiliser Pydantic pour valider les entrées/sorties.
4. **Gérer les erreurs** : Documenter les exceptions avec `@raises`.
5. **Tester** : Créer des tests unitaires pour chaque implémentation.
6. **Logger** : Utiliser `logging` pour les opérations importantes.

---

## 🔗 Liens utiles

- [PEP 544 - Protocols](https://peps.python.org/pep-0544/)
- [Pydantic Documentation](https://docs.pydantic.dev/)
- [Google Style Docstrings](https://google.github.io/styleguide/pyguide.html#38-comments-and-docstrings)
