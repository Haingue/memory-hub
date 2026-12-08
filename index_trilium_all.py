#!/usr/bin/env python3
"""
Script pour indexer toutes les notes TriliumNext dans Qdrant.

Ce script:
1. Récupère toutes les notes accessibles depuis TriliumNext.
2. Les indexe dans Qdrant avec des embeddings (all-MiniLM-L6-v2).
3. Affiche les statistiques à la fin.
"""

import sys
import os
from datetime import datetime

# Ajouter le dossier src au PYTHONPATH
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from memory_hub.connectors.trilium import TriliumConnector
from memory_hub.indexers.qdrant import QdrantIndexer
from memory_hub.connectors.base import Document, DocumentMetadata


def index_all_trilium_notes():
    """Indexer toutes les notes TriliumNext dans Qdrant."""
    print("=" * 60)
    print("🚀 Indexation de toutes les notes TriliumNext → Qdrant")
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
    
    # Vider la collection existante (optionnel)
    print("\n🗑️ Vidage de la collection existante...")
    try:
        count = indexer.clear()
        print(f"✅ {count} documents supprimés de la collection")
    except Exception as e:
        print(f"⚠️ Impossible de vider la collection: {e}")
    
    # Récupérer toutes les notes depuis TriliumNext
    print("\n🔹 Récupération de toutes les notes depuis TriliumNext...")
    try:
        # Rechercher toutes les notes (avec pagination)
        limit = 100
        offset = 0
        all_notes = []
        
        while True:
            print(f"  - Récupération des notes {offset} à {offset + limit}...")
            results = trilium.search(
                query="",  # Rechercher tout (terme vide)
                limit=limit,
                offset=offset,
                fast_search=False  # On veut tout (y compris le contenu)
            )
            
            if not results.documents:
                break
            
            all_notes.extend(results.documents)
            offset += limit
            
            if len(results.documents) < limit:
                break
        
        print(f"✅ {len(all_notes)} notes récupérées depuis TriliumNext")
        
        # Indexer les notes dans Qdrant
        print("\n🔹 Indexation des notes dans Qdrant...")
        indexed_count = 0
        skipped_count = 0
        
        for i, note in enumerate(all_notes):
            try:
                # Récupérer le contenu de la note (si fast_search=True)
                if not note.content:
                    content = trilium._get_note_content(note.metadata.source_id)
                else:
                    content = note.content
                
                # Créer un Document Memory Hub
                doc = Document(
                    id=note.id,
                    title=note.title,
                    content=content,
                    source='trilium',
                    metadata=note.metadata
                )
                
                # Indexer le document
                indexed = indexer.index_document(doc)
                indexed_count += 1
                
                if (i + 1) % 10 == 0:
                    print(f"  - {i + 1}/{len(all_notes)} notes indexées...")
                
            except Exception as e:
                skipped_count += 1
                print(f"  ⚠️ Erreur lors de l'indexation de {note.id}: {e}")
        
        print(f"✅ {indexed_count} notes indexées dans Qdrant")
        if skipped_count > 0:
            print(f"⚠️ {skipped_count} notes ignorées")
        
        # Vérifier les stats
        print("\n📊 Stats Qdrant...")
        stats = indexer.get_stats()
        print(f"✅ Collection: {stats['collection_name']}")
        print(f"✅ Nombre de points: {stats['points_count']}")
        print(f"✅ Taille des vecteurs: {stats['vector_size']}")
        
        # Effectuer une recherche de test
        print("\n🔍 Recherche de test...")
        from memory_hub.indexers.base import SearchRequest
        request = SearchRequest(
            query="Memory Hub",
            limit=5
        )
        results = indexer.search(request)
        print(f"✅ {len(results.documents)} résultats trouvés:")
        for i, doc_result in enumerate(results.documents):
            print(f"  - {i+1}. {doc_result.document_id} (score: {results.scores[i]:.4f})")
        
        print("\n" + "=" * 60)
        print("✅ Indexation terminée !")
        print("=" * 60)
        return True
        
    except Exception as e:
        print(f"❌ Erreur lors de l'indexation: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = index_all_trilium_notes()
    sys.exit(0 if success else 1)
