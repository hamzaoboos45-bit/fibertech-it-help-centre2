import json


def serialize_article(article):
    return {
        "id": article.id,
        "slug": article.slug,
        "title": article.title,
        "category": article.category.name,
        "summary": article.summary,
        "body": json.loads(article.body),
        "tags": [tag.name for tag in article.tags],
        "lastUpdated": article.last_updated.isoformat(),
    }