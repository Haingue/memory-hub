#!/usr/bin/env python3
"""
Script d'intégration entre TriliumNext et Qdrant.

Ce script récupère des documents depuis TriliumNext, les indexe dans Qdrant,
et effectue une recherche pour valider l'intégration.
"""

import sys
import os
from datetime import datetime

# Ajouter le dossier src au PYTHONPATH
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from memory_hub.connectors.trilium import TriliumConnector
from memory_hub.indexers.qdrant import QdrantIndexer
from memory_hub.connectors.base import Document, DocumentMetadata


def test_trilium_qdrant_integration():
    """Tester l'intégration TriliumNext → Qdrant."""
    print("=" * 60)
    print("🚀 Intégration TriliumNext → Qdrant")
    print("=" * 60)
    
    # Initialiser le connecteur TriliumNext
    print("\n🔹 Initialisation du connecteur TriliumNext...")
    trilium = TriliumConnector(
        api_url="http://192.168.1.220",
        api_token="JWEPNtAfjEZu_Tt1rr+0y0cEkoeBf8i8c4bz63/JyhS4C+exCZtnddfU=",
        host_header="trilium.k3s.home.haingue.fr"
    )
    
    # Initialiser l'indexeur Qdrant
    print("🔹 Initialisation de l'indexeur Qdrant...")
    indexer = QdrantIndexer(
        host='192.168.1.230',
        port=6333,
        collection_name='memory_hub'
    )
    indexer.initialize()
    
    # Récupérer des documents depuis TriliumNext
    print("\n🔹 Récupération des documents depuis TriliumNext...")
    try:
        # Récupérer la note de test créée précédemment
        note = trilium.get_by_id("vePvnEt0Zp")
        if note:
            print(f"✅ Note récupérée : {note.title} (ID: {note.id})")
            
            # Convertir en Document Memory Hub
            doc = Document(
                id=note.id,
                title=note.title,
                content=note.content,
                source='trilium',
                metadata=DocumentMetadata(
                    source='trilium',
                    source_id=note.id,
                    ontology_class='400',  # Culture
                    author='Lineyo',
                    tags=['test', 'trilium', 'qdrant'],
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow()
                )
            )
            
            # Indexer le document dans Qdrant
            print("\n🔹 Indexation du document dans Qdrant...")
            indexed = indexer.index_document(doc)
            print(f"✅ Document indexé : {indexed.id}")
            
            # Effectuer une recherche
            print("\n🔍 Recherche vectorielle...")
            from memory_hub.indexers.base import SearchRequest
            request = SearchRequest(
                query="Test Memory Hub Final",
                limit=5
            )
            results = indexer.search(request)
            print(f"✅ Résultats de la recherche : {len(results.documents)} documents trouvés")
            for i, doc_result in enumerate(results.documents):
                print(f"  - {i+1}. {doc_result.document_id} (score: {results.scores[i]:.4f})")
            
            # Vérifier les stats
            print("\n📊 Stats Qdrant...")
            stats = indexer.get_stats()
            print(f"✅ Stats : {stats}")
            
            print("\n" + "=" * 60)
            print("✅ Intégration TriliumNext → Qdrant réussie !")
            print("=" * 60)
            return True
        else:
            print("❌ Note non trouvée dans TriliumNext")
            return False
            
    except Exception as e:
        print(f"❌ Erreur lors de l'intégration : {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_trilium_qdrant_integration()
    sys.exit(0 if success else 1)
