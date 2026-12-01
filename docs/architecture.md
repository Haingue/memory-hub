# Architecture - Memory Hub

## 🎯 Vue d'ensemble

Memory Hub est conçu comme un **système modulaire** permettant à un agent IA (OpenClaw/Hermes) d'interagir avec des bases de connaissances externes (Docmost, TriliumNext) tout en bénéficiant d'une **indexation vectorielle** (Qdrant) et d'une **classification ontologique** (Dewey-like).

---

## 🏗️ Diagramme global

```mermaid
flowchart TD
    subgraph Agent["Agent OpenClaw/Hermes"]
        A[Memory Hub Skill]
    end
    
    subgraph Core["Memory Hub Core"]
        B[Orchestrateur]
        C[Connecteurs]
        D[Indexeurs]
        E[Ontologie]
    end
    
    subgraph Knowledge["Sources de connaissances"]
        F[Docmost]
        G[TriliumNext]
        H[Fichiers Markdown]
    end
    
    subgraph Storage["Stockage & Indexation"]
        I[Qdrant]
        J[(Base de données)]
    end
    
    subgraph UI["Interfaces"]
        K[Qdrant Dashboard]
        L[API REST]
    end
    
    A -->|Requête| B
    B -->|Recherche| C
    C -->|Docmost| F
    C -->|TriliumNext| G
    C -->|Markdown| H
    
    F -->|Données| D
    G -->|Données| D
    H -->|Données| D
    
    D -->|Indexation| I
    E -->|Classification| D
    
    I -->|Résultats| B
    B -->|Réponse| A
    
    I -->|Visualisation| K
    B -->|API| L
    
    style Agent fill:#f9f,stroke:#333
    style Core fill:#bbf,stroke:#333
    style Knowledge fill:#9f9,stroke:#333
    style Storage fill:#ff9,stroke:#333
    style UI fill:#99f,stroke:#333
```

---

## 🔌 Composants principaux

### 1. Orchestrateur (`memory_hub/core/orchestrator.py`)

**Rôle** : Point d'entrée unique pour toutes les opérations.

**Responsabilités** :
- Router les requêtes vers les connecteurs appropriés
- Fusionner les résultats de plusieurs sources
- Appliquer les filtres ontologiques
- Gérer les erreurs et les timeouts

**Interfaces** :
```python
class IOrchestrator(Protocol):
    def search(self, query: str, ontology_filter: Optional[str] = None) -> List[Document]: ...
    def index(self, documents: List[Document]) -> None: ...
    def get_ontology(self) -> Ontology: ...
```

---

### 2. Connecteurs (`memory_hub/connectors/`)

**Rôle** : Interfacer avec les sources de connaissances externes.

#### Interface de base (`base.py`)
```python
from abc import ABC, abstractmethod
from typing import List, Optional
from pydantic import BaseModel

class Document(BaseModel):
    id: str
    title: str
    content: str
    source: str  # "docmost", "trilium", "markdown"
    metadata: dict
    ontology_class: Optional[str] = None

class IKnowledgeSource(ABC):
    """Interface pour toutes les sources de connaissances."""
    
    @abstractmethod
    def search(self, query: str, limit: int = 10) -> List[Document]:
        """Rechercher des documents dans la source."""
        pass
    
    @abstractmethod
    def get_by_id(self, doc_id: str) -> Optional[Document]:
        """Récupérer un document par son ID."""
        pass
    
    @abstractmethod
    def list_all(self, limit: Optional[int] = None) -> List[Document]:
        """Lister tous les documents (attention aux performances)."""
        pass
```

#### Implémentations
| Connecteur | Fichier | Description |
|------------|---------|-------------|
| Docmost | `docmost.py` | Connexion à l'API REST de Docmost |
| TriliumNext | `trilium.py` | Connexion à l'API REST de TriliumNext |
| Markdown | `markdown.py` | Lecture des fichiers Markdown locaux |

---

### 3. Indexeurs (`memory_hub/indexers/`)

**Rôle** : Indexer les documents dans Qdrant pour une recherche vectorielle.

#### Interface de base (`base.py`)
```python
from abc import ABC, abstractmethod
from typing import List
from qdrant_client import QdrantClient
from qdrant_client.http.models import PointStruct

class IIndexer(ABC):
    """Interface pour les systèmes d'indexation."""
    
    @abstractmethod
    def index_document(self, document: Document) -> str:
        """Indexer un seul document. Retourne l'ID Qdrant."""
        pass
    
    @abstractmethod
    def index_documents(self, documents: List[Document]) -> List[str]:
        """Indexer plusieurs documents. Retourne les IDs Qdrant."""
        pass
    
    @abstractmethod
    def search(self, query: str, limit: int = 10) -> List[Document]:
        """Rechercher des documents similaires."""
        pass
    
    @abstractmethod
    def delete(self, qdrant_id: str) -> None:
        """Supprimer un document de l'index."""
        pass
```

#### Implémentation Qdrant (`qdrant.py`)
```python
from qdrant_client import QdrantClient
from qdrant_client.http.models import PointStruct, VectorParams, SearchRequest
from typing import List, Optional
import logging

class QdrantIndexer(IIndexer):
    def __init__(
        self,
        host: str = "localhost",
        port: int = 6333,
        collection_name: str = "memory_hub"
    ):
        self.client = QdrantClient(host=host, port=port)
        self.collection_name = collection_name
        self._initialize_collection()
        self.logger = logging.getLogger(__name__)
    
    def _initialize_collection(self) -> None:
        """Créer la collection si elle n'existe pas."""
        try:
            self.client.get_collection(self.collection_name)
        except Exception:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=384,  # Taille des embeddings (ex: all-MiniLM-L6-v2)
                    distance="Cosine"
                )
            )
            self.logger.info(f"Collection {self.collection_name} créée")
```

---

### 4. Ontologie (`memory_hub/ontology/`)

**Rôle** : Classifier les documents selon une hiérarchie Dewey-like.

#### Structure (`dewey.yaml`)
```yaml
# Format :
# <ID>:
#   name: "Nom de la catégorie"
#   description: "Description optionnelle"
#   children: { sous-catégories }

000:
  name: "Domaines de la vie"
  description: "Informations personnelles, santé, organisation"
  children:
    001:
      name: "Rendez-vous"
      description: "Calendrier et événements"
    002:
      name: "Médical"
      description: "Dossiers médicaux, ordonnances"
    003:
      name: "Info perso"
      description: "Documents administratifs"

100:
  name: "Programmation"
  description: "Tout ce qui concerne le développement logiciel"
  children:
    101:
      name: "Langages"
      children:
        1011:
          name: "Python"
        1012:
          name: "Java"
        1013:
          name: "Rust"
    102:
      name: "Frameworks"
      children:
        1021:
          name: "Spring Boot"
        1022:
          name: "React"
        1023:
          name: "Vue.js"

200:
  name: "Domotique & Self-Hosting"
  description: "Infrastructure personnelle et automatisation"
  children:
    201:
      name: "Kubernetes"
    202:
      name: "Docker"
    203:
      name: "Traefik"
    204:
      name: "Ansible"

300:
  name: "AI & Robotique"
  description: "Intelligence artificielle et robotique"
  children:
    301:
      name: "Machine Learning"
    302:
      name: "LLMs"
    303:
      name: "Robotique"

004:
  name: "Culture"
  description: "Livres, films, musique"
  children:
    0041:
      name: "Livres"
    0042:
      name: "Films"
    0043:
      name: "Musique"
```

#### Chargeur (`loader.py`)
```python
import yaml
from pathlib import Path
from typing import Dict, Optional
from pydantic import BaseModel

class OntologyNode(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    children: Dict[str, "OntologyNode"] = {}

class Ontology(BaseModel):
    root: OntologyNode
    
    def get_node(self, path: str) -> Optional[OntologyNode]:
        """Récupérer un nœud par son chemin (ex: '100.101.1011')."""
        pass
    
    def classify(self, text: str) -> Optional[str]:
        """Classer un texte dans l'ontologie (à implémenter avec NLP)."""
        pass

class OntologyLoader:
    def __init__(self, yaml_path: Path):
        self.yaml_path = yaml_path
        self.ontology = self._load()
    
    def _load(self) -> Ontology:
        with open(self.yaml_path) as f:
            data = yaml.safe_load(f)
        # Conversion des données YAML en OntologyNode
        return Ontology(root=self._build_tree(data))
```

---

### 5. Intégration OpenClaw (`memory_hub/openclaw/`)

**Rôle** : Fournir un skill pour que l'agent OpenClaw puisse utiliser Memory Hub.

#### Skill (`skill.py`)
```python
"""
Memory Hub Skill pour OpenClaw

Ce skill permet à un agent OpenClaw d'interagir avec Memory Hub
pour rechercher et indexer des documents.
"""

from typing import List, Optional
from memory_hub.core.orchestrator import Orchestrator
from memory_hub.connectors.base import Document

class MemoryHubSkill:
    """Skill OpenClaw pour Memory Hub."""
    
    def __init__(self, orchestrator: Orchestrator):
        self.orchestrator = orchestrator
        self.name = "memory-hub"
        self.description = "Recherche et gestion de la mémoire externe"
        self.version = "0.1.0"
    
    def search(
        self,
        query: str,
        ontology_filter: Optional[str] = None,
        limit: int = 5
    ) -> List[Document]:
        """
        Rechercher des documents dans les bases de connaissances.
        
        Args:
            query: Requête de recherche
            ontology_filter: Filtre par catégorie ontologique (ex: "100.101")
            limit: Nombre maximum de résultats
        
        Returns:
            Liste de documents pertinents
        """
        return self.orchestrator.search(query, ontology_filter, limit)
    
    def index_markdown(self, file_path: str) -> str:
        """
        Indexer un fichier Markdown dans Qdrant.
        
        Args:
            file_path: Chemin vers le fichier Markdown
        
        Returns:
            ID Qdrant du document indexé
        """
        # Implémentation à venir
        pass
    
    def get_ontology(self) -> dict:
        """Récupérer la structure de l'ontologie."""
        return self.orchestrator.get_ontology().model_dump()
```

---

## 🔄 Flux de données

### 1. Recherche
```mermaid
sequenceDiagram
    participant Agent
    participant Orchestrateur
    participant Connecteurs
    participant Qdrant
    
    Agent->>Orchestrateur: search("Kubernetes deployment")
    Orchestrateur->>Connecteurs: search("Kubernetes deployment")
    Connecteurs->>Docmost: Requête API
    Connecteurs->>TriliumNext: Requête API
    Docmost-->>Connecteurs: Résultats
    TriliumNext-->>Connecteurs: Résultats
    Connecteurs->>Orchestrateur: Documents fusionnés
    Orchestrateur->>Qdrant: Recherche vectorielle
    Qdrant-->>Orchestrateur: Résultats similaires
    Orchestrateur->>Agent: Top 5 documents
```

### 2. Indexation
```mermaid
sequenceDiagram
    participant Agent
    participant Orchestrateur
    participant Connecteurs
    participant Qdrant
    
    Agent->>Orchestrateur: index_markdown("/path/to/notes.md")
    Orchestrateur->>Connecteurs: Lire fichier Markdown
    Connecteurs-->>Orchestrateur: Document
    Orchestrateur->>Qdrant: Indexer document
    Qdrant-->>Orchestrateur: ID Qdrant
    Orchestrateur->>Agent: Confirmation
```

---

## 🛡️ Bonnes pratiques

### 1. Modularité
- **Chaque composant** doit implémenter une **interface** (ex: `IKnowledgeSource`, `IIndexer`)
- **Pas de dépendances directes** entre connecteurs et indexeurs
- **Injection de dépendances** pour faciliter les tests

### 2. Gestion des erreurs
- **Timeouts** : 10s pour les requêtes API, 30s pour les opérations lourdes
- **Retry** : 3 tentatives avec backoff exponentiel
- **Logs** : Utiliser `logging` avec niveau configurable

### 3. Performances
- **Cache** : Mettre en cache les résultats de recherche (TTL: 5min)
- **Batch** : Indexer les documents par lots de 100
- **Async** : Utiliser `asyncio` pour les opérations I/O

### 4. Sécurité
- **Tokens API** : Ne jamais logger les tokens
- **Validation** : Valider toutes les entrées/sorties avec Pydantic
- **Rate limiting** : Limiter à 10 requêtes/seconde par source

---

## 📊 Métriques

| Métrique | Description | Outil |
|----------|-------------|-------|
| Temps de réponse | Temps moyen pour une recherche | Prometheus |
| Taux d'erreur | % de requêtes en échec | Prometheus |
| Documents indexés | Nombre total de documents dans Qdrant | Qdrant |
| Requêtes par source | Répartition des requêtes | Prometheus |

---

## 🔮 Évolution

### Court terme (v0.2.0)
- [ ] Ajouter un connecteur pour Notion
- [ ] Implémenter la classification automatique (NLP)
- [ ] Ajouter une API REST

### Moyen terme (v0.3.0)
- [ ] Interface web pour la gestion
- [ ] Synchronisation automatique avec les sources
- [ ] Support de Neo4j pour l'ontologie

### Long terme (v1.0.0)
- [ ] Plugin pour Obsidian
- [ ] Intégration avec LangChain/LlamaIndex
- [ ] Support multi-agents
