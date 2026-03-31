from elasticsearch import AsyncElasticsearch
from fastapi import APIRouter, Depends, Query
from app.core.esclient import get_es_client


router = APIRouter(tags=["Search"])

@router.get("/search")
async def general_search(
    q: str = Query(..., min_length=2),
    resource_type: str = Query(None, alias="type"),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    es: AsyncElasticsearch = Depends(get_es_client)
):
    offset = (page - 1) * limit

    search_query = {
        "bool": {
            "should": [
                {
                    "multi_match": {
                        "query": q,
                        "type": "bool_prefix",
                        "fields": [
                            "name^5",
                            "name._2gram^3",
                            "name._3gram^3",
                            "city^3",
                            "genre^2"
                        ],
                        "fuzziness": "AUTO"
                    }
                },

                {
                    "wildcard": {
                        "name": {
                            "value": f"*{q.lower()}*",
                            "boost": 1.0
                        }
                    }
                }
            ]
        }
    }

    filters = []
    if resource_type:
        filters.append({"term": {"type": resource_type}})


    query = {
        "from": offset,
        "size": limit,
        "query": {
            "bool": {
                "must": [search_query],
                "filter": filters
            }
        },
        "highlight": {
            "fields": {
                "name": {},
                "city": {},
                "genre": {}
            }
        },
        "sort": [{"_score": {"order": "desc"}}]
    }

    response = await es.search(index="search_index", body=query)

    results = []
    for hit in response["hits"]["hits"]:
        source = hit["_source"]
        results.append({
            "id": source["id"],
            "type": source["type"],
            "name": source["name"],
            "score": hit["_score"]
        })

    return {
        "total": response["hits"]["total"]["value"],
        "results": results
    }
