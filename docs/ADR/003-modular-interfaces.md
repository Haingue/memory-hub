# ADR 003: Interfaces modulaires pour réduire la dette technique

## 📅 Statut
✅ **Accepté** - 2026-12-01

## 🎯 Contexte

Lineyo a explicitement demandé que **chaque composant soit bien interfacé** pour :
1. **Réduire la dette technique**
2. **Permettre de changer facilement les implémentations**
3. **Faciliter les tests unitaires**
4. **Améliorer la maintenabilité**

Les options envisagées étaient :
- **Interfaces abstraites (ABC)** : Utiliser `abc.ABC` de Python
- **Protocoles (Protocol)** : Utiliser `typing.Protocol` (Python 3.8+)
- **Classes de base concrètes** : Fournir une implémentation par défaut
- **Duck typing** : Pas d'interfaces formelles, juste des conventions

## ⚖️ Décision

**Nous utilisons une combinaison de `typing.Protocol` et `abc.ABC`** pour les raisons suivantes :

### ✅ Avantages

#### 1. `typing.Protocol` (pour les interfaces "structurales")
- **Pas de dépendance d'héritage** : Une classe implémente un protocole si elle a les bonnes méthodes, sans hériter explicitement
- **Flexible** : Permet d'utiliser des classes tierces sans modification
- **Typage statique** : Compatible avec mypy/pyright
- **Moderne** : Recommandé par la PEP 544

Exemple :
```python
from typing import Protocol, List

class IKnowledgeSource(Protocol):
    def search(self, query: str, limit: int = 10) -> List[Document]: ...
    def get_by_id(self, doc_id: str) -> Optional[Document]: ...

# Toute classe avec ces méthodes implémente IKnowledgeSource
class DocmostConnector:
    def search(self, query: str, limit: int = 10) -> List[Document]:
        ...
    def get_by_id(self, doc_id: str) -> Optional[Document]:
        ...

# Utilisation
def use_source(source: IKnowledgeSource) -> None:
    results = source.search("test")
    
# DocmostConnector est compatible avec IKnowledgeSource
use_source(DocmostConnector())
```

#### 2. `abc.ABC` (pour les classes de base avec implémentation partielle)
- **Méthodes abstraites** : Oblige les sous-classes à implémenter certaines méthodes
- **Implémentation par défaut** : Peut fournir des méthodes concrètes
- **Héritage explicite** : Plus clair pour les développeurs

Exemple :
```python
from abc import ABC, abstractmethod
from typing import List, Optional

class BaseKnowledgeSource(ABC):
    @abstractmethod
    def search(self, query: str, limit: int = 10) -> List[Document]:
        pass
    
    def get_by_id(self, doc_id: str) -> Optional[Document]:
        """Implémentation par défaut (optionnelle)"""
        results = self.search(doc_id, limit=1)
        return results[0] if results else None

class DocmostConnector(BaseKnowledgeSource):
    def search(self, query: str, limit: int = 10) -> List[Document]:
        # Implémentation spécifique
        ...
```

### ❌ Alternatives rejetées

| Option | Pourquoi rejeté |
|--------|-----------------|
| Duck typing seul | Pas de vérification statique, risque d'erreurs à l'exécution |
| Classes de base concrètes | Moins flexible, héritage forcé |

## 📦 Interfaces définies

### 1. Sources de connaissances (`memory_hub/connectors/base.py`)

```python
from typing import Protocol, List, Optional
from pydantic import BaseModel

class Document(BaseModel):
    id: str
    title: str
    content: str
    source: str  # "docmost", "trilium", "markdown"
    metadata: dict
    ontology_class: Optional[str] = None

class IKnowledgeSource(Protocol):
    """Interface pour toutes les sources de connaissances."""
    
    def search(self, query: str, limit: int = 10) -> List[Document]:
        """Rechercher des documents dans la source."""
        ...
    
    def get_by_id(self, doc_id: str) -> Optional[Document]:
        """Récupérer un document par son ID."""
        ...
    
    def list_all(self, limit: Optional[int] = None) -> List[Document]:
        """Lister tous les documents."""
        ...
```

### 2. Indexeurs (`memory_hub/indexers/base.py`)

```python
from typing import Protocol, List
from memory_hub.connectors.base import Document

class IIndexer(Protocol):
    """Interface pour les systèmes d'indexation."""
    
    def index_document(self, document: Document) -> str:
        """Indexer un seul document. Retourne l'ID d'index."""
        ...
    
    def index_documents(self, documents: List[Document]) -> List[str]:
        """Indexer plusieurs documents. Retourne les IDs d'index."""
        ...
    
    def search(self, query: str, limit: int = 10) -> List[Document]:
        """Rechercher des documents similaires."""
        ...
    
    def delete(self, index_id: str) -> None:
        """Supprimer un document de l'index."""
        ...
    
    def clear(self) -> None:
        """Supprimer tous les documents de l'index."""
        ...
```

### 3. Ontologie (`memory_hub/ontology/base.py`)

```python
from typing import Protocol, Optional, Dict
from pydantic import BaseModel

class OntologyNode(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    children: Dict[str, "OntologyNode"] = {}

class IOntology(Protocol):
    """Interface pour le système d'ontologie."""
    
    def get_node(self, path: str) -> Optional[OntologyNode]:
        """Récupérer un nœud par son chemin (ex: '100.101')."""
        ...
    
    def classify(self, text: str) -> Optional[str]:
        """Classer un texte dans l'ontologie."""
        ...
    
    def get_all_nodes(self) -> Dict[str, OntologyNode]:
        """Récupérer tous les nœuds."""
        ...
```

### 4. Orchestrateur (`memory_hub/core/orchestrator.py`)

```python
from typing import Protocol, List, Optional
from memory_hub.connectors.base import Document
from memory_hub.ontology.base import IOntology

class IOrchestrator(Protocol):
    """Interface pour l'orchestrateur principal."""
    
    def search(
        self,
        query: str,
        ontology_filter: Optional[str] = None,
        limit: int = 10
    ) -> List[Document]:
        """Rechercher des documents."""
        ...
    
    def index(self, documents: List[Document]) -> List[str]:
        """Indexer des documents."""
        ...
    
    def get_ontology(self) -> IOntology:
        """Récupérer l'ontologie."""
        ...
```

## 🔧 Implémentation des interfaces

### 1. Factory Pattern pour les connecteurs

```python
from typing import Dict, Type
from memory_hub.connectors.base import IKnowledgeSource

class ConnectorFactory:
    """Fabrique pour créer des connecteurs."""
    
    _connectors: Dict[str, Type[IKnowledgeSource]] = {}
    
    @classmethod
    def register(cls, source_type: str, connector_class: Type[IKnowledgeSource]) -> None:
        """Enregistrer un nouveau type de connecteur."""
        cls._connectors[source_type] = connector_class
    
    @classmethod
    def create(
        cls,
        source_type: str,
        **kwargs
    ) -> IKnowledgeSource:
        """Créer un connecteur du type spécifié."""
        if source_type not in cls._connectors:
            raise ValueError(f"Type de connecteur inconnu: {source_type}")
        return cls._connectors[source_type](**kwargs)

# Enregistrement des connecteurs
ConnectorFactory.register("docmost", DocmostConnector)
ConnectorFactory.register("trilium", TriliumConnector)
ConnectorFactory.register("markdown", MarkdownConnector)
```

### 2. Injection de dépendances

```python
from typing import List
from memory_hub.connectors.base import IKnowledgeSource
from memory_hub.indexers.base import IIndexer

class MemoryHub:
    """Classe principale de Memory Hub."""
    
    def __init__(
        self,
        sources: List[IKnowledgeSource],
        indexer: IIndexer
    ):
        self.sources = sources
        self.indexer = indexer
    
    def search(self, query: str) -> List[Document]:
        """Rechercher dans toutes les sources."""
        all_results = []
        for source in self.sources:
            all_results.extend(source.search(query))
        return all_results
```

## 🧪 Tests unitaires

Grâce aux interfaces, les tests sont simplifiés :

```python
from unittest.mock import Mock
from memory_hub.connectors.base import IKnowledgeSource, Document

class MockKnowledgeSource:
    """Mock pour les tests."""
    
    def search(self, query: str, limit: int = 10) -> List[Document]:
        return [
            Document(
                id="1",
                title="Test",
                content="Contenu de test",
                source="mock",
                metadata={}
            )
        ]
    
    def get_by_id(self, doc_id: str) -> Optional[Document]:
        return None
    
    def list_all(self, limit: Optional[int] = None) -> List[Document]:
        return []

# Dans les tests
def test_search():
    source: IKnowledgeSource = MockKnowledgeSource()
    results = source.search("test")
    assert len(results) == 1
```

## 📊 Avantages de cette approche

| Bénéfice | Description |
|----------|-------------|
| **Modularité** | Chaque composant peut être remplacé indépendamment |
| **Testabilité** | Facile à mock pour les tests unitaires |
| **Typage statique** | Vérification avec mypy/pyright |
| **Documentation** | Les interfaces servent de documentation |
| **Évolutivité** | Ajout de nouvelles implémentations sans modifier le code existant |
| **Découplage** | Pas de dépendances directes entre composants |

## 🔄 Évolution

### Court terme
- [ ] **Documenter toutes les interfaces** dans `docs/api-contracts.md`
- [ ] **Ajouter des tests** pour chaque implémentation

### Moyen terme
- [ ] **Créer un système de plugins** pour charger dynamiquement des connecteurs
- [ ] **Ajouter des interfaces pour** :
  - Les embedders (modèles de vectorisation)
  - Les systèmes de cache
  - Les loggers

### Long terme
- [ ] **Utiliser un conteneur IoC** (ex: `dependency-injector`) pour une gestion avancée des dépendances

## 📝 Notes

- **Inspiration** : [Clean Architecture](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html)
- **Outils** : [mypy](http://mypy-lang.org/), [pyright](https://github.com/microsoft/pyright)
- **Bonnes pratiques** : [SOLID Principles](https://fr.wikipedia.org/wiki/SOLID_(informatique))

## 🏷️ Tags
`architecture`, `interfaces`, `modularité`, `tests`, `dette-technique`, `SOLID`
