#!/usr/bin/env python3
"""
Script pour tester la récupération des notes TriliumNext.
"""

import sys
import os

# Ajouter le dossier src au PYTHONPATH
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from memory_hub.connectors.trilium import TriliumConnector


def test_trilium_search():
    """Tester la récupération des notes TriliumNext."""
    print("=" * 60)
    print("🚀 Test de la récupération des notes TriliumNext")
    print("=" * 60)
    
    # Initialiser le connecteur
    print("\n🔹 Initialisation du connecteur TriliumNext...")
    trilium = TriliumConnector(
        api_url='http://192.168.1.220',
        api_token='JWEPNtAfjEZu_Tt1rr+0y0cEkoeBf8i8c4bz63/JyhS4C+exCZtnddfU=',
        host_header='trilium.k3s.home.haingue.fr'
    )
    
    # Essayer de récupérer la note de test
    print("\n🔹 Récupération de la note vePvnEt0Zp...")
    note = trilium.get_by_id('vePvnEt0Zp')
    if note:
        print(f"✅ Note trouvée: {note.title}")
        print(f"   ID: {note.id}")
        print(f"   Contenu: {note.content[:100]}...")
    else:
        print("❌ Note non trouvée")
    
    # Essayer une recherche avec *
    print("\n🔹 Recherche avec *...")
    results = trilium.search(query='*', limit=10, fast_search=True)
    print(f"✅ {len(results.documents)} notes trouvées")
    for doc in results.documents:
        print(f"   - {doc.id}: {doc.title}")
    
    # Essayer une recherche avec un terme vide
    print("\n🔹 Recherche avec un terme vide...")
    results = trilium.search(query='', limit=10, fast_search=True)
    print(f"✅ {len(results.documents)} notes trouvées")
    for doc in results.documents:
        print(f"   - {doc.id}: {doc.title}")
    
    # Essayer une recherche sans ancestorNoteId
    print("\n🔹 Recherche sans ancestorNoteId...")
    results = trilium.search(query='Test', limit=10, fast_search=True)
    print(f"✅ {len(results.documents)} notes trouvées")
    for doc in results.documents:
        print(f"   - {doc.id}: {doc.title}")
    
    print("\n" + "=" * 60)
    print("✅ Test terminé")
    print("=" * 60)


if __name__ == "__main__":
    test_trilium_search()
