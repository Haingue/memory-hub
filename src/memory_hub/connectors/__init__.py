"""
Connecteurs pour les sources de connaissances.

Ce module contient les implémentations des connecteurs pour :
- Docmost
- TriliumNext
- Fichiers Markdown
"""

from memory_hub.connectors.base import (
    Document,
    DocumentMetadata,
    IKnowledgeSource,
    SearchResult,
)

__all__ = [
    "Document",
    "DocumentMetadata",
    "IKnowledgeSource",
    "SearchResult",
]
