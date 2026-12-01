#!/usr/bin/env python3
"""
Exemple d'utilisation de Memory Hub.

Ce script montre comment utiliser les différents composants de Memory Hub :
- Charger l'ontologie
- Effectuer des recherches
- Indexer des documents
"""

import logging
import os
from pathlib import Path
from typing import Dict

from dotenv import load_dotenv

# Charger les variables d'environnement
load_dotenv()

# Configurer le logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def main():
    """Exemple d'utilisation de Memory Hub."""
    
    logger.info("Démarrage de l'exemple Memory Hub")
    
    # =========================================================================
    # 1. Charger l'ontologie
    # =========================================================================
    logger.info("Chargement de l'ontologie...")
    
    from memory_hub.ontology.loader import YamlOntology
    
    ontology_path = Path(__file__).parent.parent / "src" / "memory_hub" / "ontology" / "dewey.yaml"
    ontology = YamlOntology(ontology_path)
    
    # Afficher la racine
    root = ontology.get_root()
    logger.info(f"Ontologie chargée: {root.name} ({root.id})")
    
    # Afficher quelques nœuds
    children = ontology.get_children(root.id)
    logger.info(f"Catégories principales: {[child.name for child in children]}")
    
    # Tester la classification (basique pour l'instant)
    test_text = "Guide d'installation de Kubernetes sur K3S"
    classification = ontology.classify(test_text)
    logger.info(f"Classification de '{test_text}': {classification.node.path}")
    
    # =========================================================================
    # 2. Initialiser Qdrant (si disponible)
    # =========================================================================
    logger.info("Initialisation de Qdrant...")
    
    try:
        from qdrant_client import QdrantClient
        from memory_hub.indexers.qdrant import QdrantIndexer
        
        qdrant_host = os.getenv("QDRANT_HOST", "localhost")
        qdrant_port = int(os.getenv("QDRANT_PORT", "6333"))
        collection_name = os.getenv("QDRANT_COLLECTION_NAME", "memory_hub")
        
        # Créer l'indexeur
        indexer = QdrantIndexer(
            host=qdrant_host,
            port=qdrant_port,
            collection_name=collection_name
        )
        indexer.initialize()
        
        logger.info(f"Qdrant connecté à {qdrant_host}:{qdrant_port}")
        
        # Tester l'indexation (avec un document factice)
        from memory_hub.connectors.base import Document, DocumentMetadata
        
        doc = Document(
            id="test_doc_1",
            title="Test Document",
            content="Ceci est un document de test pour Memory Hub.",
            url=None,
            metadata=DocumentMetadata(
                source="test",
                source_id="1",
                ontology_class="100"  # Programmation
            )
        )
        
        indexed = indexer.index_document(doc)
        logger.info(f"Document indexé avec ID: {indexed.id}")
        
        # Tester la recherche
        from memory_hub.indexers.base import SearchRequest
        
        request = SearchRequest(
            query="Memory Hub",
            limit=5
        )
        results = indexer.search(request)
        logger.info(f"Recherche vectorielle: {len(results.documents)} résultats")
        
    except ImportError:
        logger.warning("Qdrant client non disponible. Installation: uv add qdrant-client")
    except Exception as e:
        logger.error(f"Erreur avec Qdrant: {e}")
    
    # =========================================================================
    # 3. Initialiser les connecteurs (si les APIs sont disponibles)
    # =========================================================================
    logger.info("Initialisation des connecteurs...")
    
    # Pour l'instant, on crée un connecteur factice
    from memory_hub.connectors.base import IKnowledgeSource, Document, DocumentMetadata, SearchResult
    
    class MockKnowledgeSource(IKnowledgeSource):
        """Connecteur factice pour les tests."""
        
        def __init__(self, name: str):
            self.name = name
        
        def search(self, query: str, limit: int = 10, offset: int = 0) -> SearchResult:
            """Recherche factice."""
            docs = [
                Document(
                    id=f"{self.name}_{i}",
                    title=f"Résultat {i} pour {query}",
                    content=f"Contenu du résultat {i} pour la requête '{query}'",
                    url=None,
                    metadata=DocumentMetadata(
                        source=self.name,
                        source_id=str(i),
                        ontology_class="100"
                    )
                )
                for i in range(min(limit, 3))
            ]
            return SearchResult(
                documents=docs,
                total=3,
                query=query,
                source=self.name,
                execution_time_ms=10.0
            )
        
        def get_by_id(self, doc_id: str) -> Document | None:
            """Récupérer un document par ID."""
            return None
        
        def list_all(self, limit: int | None = None, offset: int = 0) -> SearchResult:
            """Lister tous les documents."""
            return SearchResult(
                documents=[],
                total=0,
                query="",
                source=self.name,
                execution_time_ms=5.0
            )
        
        def get_metadata(self) -> Dict[str, Any]:
            """Métadonnées du connecteur."""
            return {"name": self.name, "type": "mock"}
        
        def health_check(self) -> bool:
            """Vérification de santé."""
            return True
    
    # Créer des connecteurs factices
    sources: Dict[str, IKnowledgeSource] = {
        "docmost": MockKnowledgeSource("docmost"),
        "trilium": MockKnowledgeSource("trilium")
    }
    
    logger.info(f"Connecteurs initialisés: {list(sources.keys())}")
    
    # =========================================================================
    # 4. Initialiser l'orchestrateur
    # =========================================================================
    logger.info("Initialisation de l'orchestrateur...")
    
    from memory_hub.core.orchestrator import Orchestrator
    
    # Si Qdrant est disponible, l'utiliser, sinon None
    try:
        indexer = QdrantIndexer(
            host=qdrant_host,
            port=qdrant_port,
            collection_name=collection_name
        )
        indexer.initialize()
    except:
        indexer = None
    
    orchestrator = Orchestrator(
        sources=sources,
        indexer=indexer,  # type: ignore
        ontology=ontology
    )
    
    logger.info("Orchestrateur initialisé")
    
    # =========================================================================
    # 5. Effectuer une recherche
    # =========================================================================
    logger.info("Test de recherche...")
    
    from memory_hub.core.orchestrator import OrchestratorSearchRequest
    
    request = OrchestratorSearchRequest(
        query="Kubernetes",
        limit=5,
        use_vector_search=indexer is not None,
        use_keyword_search=True
    )
    
    result = orchestrator.search(request)
    
    logger.info(f"Recherche terminée: {len(result.documents)} résultats")
    for i, doc in enumerate(result.documents, 1):
        logger.info(f"  {i}. {doc.title} (source: {doc.source})")
    
    # =========================================================================
    # 6. Tester le skill OpenClaw
    # =========================================================================
    logger.info("Test du skill OpenClaw...")
    
    from memory_hub.openclaw.skill import MemoryHubSkill, MemoryHubSkillRequest
    
    skill = MemoryHubSkill(orchestrator)
    
    # Tester la recherche
    skill_request = MemoryHubSkillRequest(
        action="search",
        query="Kubernetes",
        limit=3
    )
    
    skill_response = skill.execute(skill_request)
    
    if skill_response.success:
        logger.info(f"Skill: {len(skill_response.documents)} résultats trouvés")
        for i, doc in enumerate(skill_response.documents, 1):
            logger.info(f"  {i}. {doc.title}")
    else:
        logger.error(f"Skill: Erreur - {skill_response.error}")
    
    # =========================================================================
    # 7. Vérification de santé
    # =========================================================================
    logger.info("Vérification de santé...")
    
    health = orchestrator.health_check()
    for component, status in health.items():
        status_str = "✅" if status else "❌"
        logger.info(f"  {component}: {status_str}")
    
    logger.info("Exemple terminé avec succès !")


if __name__ == "__main__":
    main()
