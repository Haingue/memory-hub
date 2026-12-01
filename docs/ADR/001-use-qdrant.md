# ADR 001: Utilisation de Qdrant pour l'indexation vectorielle

## 📅 Statut
✅ **Accepté** - 2026-12-01

## 🎯 Contexte

Nous avons besoin d'un système d'indexation vectorielle pour permettre à l'agent de :
1. Effectuer des **recherches sémantiques** dans les bases de connaissances
2. Trouver des documents **similaires** à une requête ou à un autre document
3. **Classer** les documents selon leur contenu

Les options envisagées étaient :
- **Qdrant** : Base de données vectorielle open-source, optimisée pour la recherche
- **Weaviate** : Alternative avec support natif pour les graphes
- **Pinecone** : Service managé (mais pas auto-hébergé)
- **Elasticsearch** : Solution plus lourde, mais avec support vectoriel
- **FAISS** (Facebook) : Bibliothèque locale, mais pas de persistence facile

## ⚖️ Décision

**Nous choisissons Qdrant** pour les raisons suivantes :

### ✅ Avantages
1. **Open-source et auto-hébergé** : Compatible avec l'infrastructure K3S de Lineyo
2. **Performances** : Optimisé pour la recherche vectorielle à grande échelle
3. **Flexibilité** : Support de multiples distances (Cosine, Dot, Euclidean)
4. **API REST** : Facile à intégrer avec Python
5. **Dashboard intégré** : Interface web pour visualiser les données (requis par Lineyo)
6. **Compatibilité** : Fonctionne avec CocoIndex (mentionné par Lineyo)
7. **Léger** : Peut tourner en local ou dans un container Docker
8. **Filtres** : Support des filtres métadonnées (pour l'ontologie)

### ❌ Inconvénients
1. **Moins mature** que Weaviate ou Pinecone (mais en croissance rapide)
2. **Pas de support natif pour les graphes** (mais pas nécessaire pour v1)

## 🔍 Alternatives rejetées

| Option | Pourquoi rejeté |
|--------|-----------------|
| Weaviate | Plus lourd, complexité inutile pour nos besoins initiaux |
| Pinecone | Service managé (pas compatible avec l'auto-hébergement) |
| Elasticsearch | Trop complexe pour une simple recherche vectorielle |
| FAISS | Pas de persistence facile, pas d'API REST |

## 📦 Conséquences

### Positives
- **Intégration facile** avec l'existant (Docker/K3S)
- **Dashboard natif** pour l'audit (requis par Lineyo)
- **Performances** adaptées à la taille des données de Lineyo
- **Extensible** : Peut être remplacé plus tard si besoin

### Négatives
- **Apprentissage** : Nouvelle technologie à maîtriser
- **Maintenance** : À mettre à jour régulièrement

## 🔗 Liens
- [Site officiel Qdrant](https://qdrant.tech/)
- [GitHub Qdrant](https://github.com/qdrant/qdrant)
- [Documentation](https://qdrant.github.io/qdrant/)
- [Client Python](https://github.com/qdrant/qdrant-client)

## 📝 Notes

- **Version utilisée** : Qdrant v1.7.0+
- **Client Python** : `qdrant-client>=1.7.0`
- **Taille des embeddings** : 384 (compatible avec `all-MiniLM-L6-v2`)
- **Distance** : Cosine (recommandée pour les embeddings)

## 🏷️ Tags
`indexation`, `vectoriel`, `qdrant`, `recherche`, `performance`
