from elasticsearch import AsyncElasticsearch
from app.settings import Config

ES_HOST = Config.ELASTICSEARCH_URL

es_client = AsyncElasticsearch(
    hosts=[ES_HOST],
    retry_on_timeout=True,
    max_retries=10
)

async def get_es_client():
    try:
        yield es_client
    finally:
        pass

async def close_es_client():
    await es_client.close()


INDEX_NAME = "search_index"
INDEX_CONFIG = {
    "settings": {
        "analysis": {
            "analyzer": {
                "movie_analyzer": {
                    "type": "custom",
                    "tokenizer": "standard",
                    "filter": ["lowercase", "asciifolding"]
                }
            }
        }
    },
    "mappings": {
        "properties": {
            "id": {"type": "keyword"},
            "type": {"type": "keyword"},
            "name": {
                "type": "search_as_you_type",
                "analyzer": "movie_analyzer"
            },
            "genre": {
                "type": "search_as_you_type",
                "analyzer": "movie_analyzer"
            },
            "city": {
                "type": "search_as_you_type",
                "analyzer": "movie_analyzer"
            },
            "rating": {"type": "keyword"},
            "address": {"type": "text", "analyzer": "movie_analyzer"},
            "created_at": {"type": "date"}
        }
    }
}
