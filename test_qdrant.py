#!/usr/bin/env python3
"""
Script de test pour l'indexeur Qdrant.
"""

import sys
import os
from datetime import datetime

# Ajouter le dossier src au PYTHONPATH
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from memory_hub.indexers.qdrant import QdrantIndexer
from memory_hub.connectors.base import Document, DocumentMetadata


def test_qdrant_indexer():
    """Tester l'indexeur Qdrant."""
    print("=" * 60)
    print("🚀 Test de l'indexeur Qdrant")
    print("=" * 60)
    
    # Initialiser l'indexeur
    indexer = QdrantIndexer(
        host='192.168.1.230',
        port=6333,
        collection_name='test_memory_hub'
    )
    
    # Initialiser la collection
    print("\n🔹 Initialisation de la collection...")
    try:
        indexer.initialize()
        print("✅ Collection initialisée !")
    except Exception as e:
        print(f"❌ Erreur lors de l'initialisation : {e}")
        return False
    
    # Créer un document de test avec un ID numérique
    doc = Document(
        id='1',
        title='Test Memory Hub avec Qdrant',
        content='Ceci est un document de test pour valider l\'intégration entre Memory Hub et Qdrant.',
        source='trilium',
        metadata=DocumentMetadata(
            source='trilium',
            source_id='1'
        )
    )
    
    # Indexer le document
    print("\n🔹 Indexation du document...")
    try:
        indexed = indexer.index_document(doc)
        print(f"✅ Document indexé : {indexed.id}")
    except Exception as e:
        print(f"❌ Erreur lors de l'indexation : {e}")
        return False
    
    # Vérifier les stats
    print("\n📊 Récupération des stats...")
    try:
        stats = indexer.get_stats()
        print(f"✅ Stats : {stats}")
    except Exception as e:
        print(f"❌ Erreur lors de la récupération des stats : {e}")
        return False
    
    # Effectuer une recherche
    print("\n🔍 Recherche vectorielle...")
    try:
        from memory_hub.indexers.base import SearchRequest
        request = SearchRequest(
            query="test Memory Hub Qdrant",
            limit=5
        )
        results = indexer.search(request)
        print(f"✅ Résultats de la recherche : {len(results.documents)} documents trouvés")
        for i, doc in enumerate(results.documents):
            print(f"  - {i+1}. {doc.document_id} (score: {results.scores[i]:.4f})")
    except Exception as e:
        print(f"❌ Erreur lors de la recherche : {e}")
        return False
    
    # Vérifier le health check
    print("\n🏥 Health check...")
    try:
        health = indexer.health_check()
        print(f"✅ Health check : {'OK' if health else 'KO'}")
    except Exception as e:
        print(f"❌ Erreur lors du health check : {e}")
        return False
    
    print("\n" + "=" * 60)
    print("✅ Tous les tests ont réussi !")
    print("=" * 60)
    return True


if __name__ == "__main__":
    success = test_qdrant_indexer()
    sys.exit(0 if success else 1)
