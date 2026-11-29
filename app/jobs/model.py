from opensearchpy import AsyncOpenSearch
from opensearchpy.exceptions import RequestError


JOBS_INDEX = "jobs"

JOBS_BODY = {
    "mappings": {
        "dynamic": "strict",
        "properties": {
            "customer_id": {"type": "keyword"},
            "job_title": {
                "type": "text",
                "fields": {"keyword": {"type": "keyword"}}
            },
            "description": {"type": "text"},
            "module": {"type": "keyword"},
            "submodule": {"type": "keyword"},
            "started_by": {"type": "keyword"},
            "added_ts": {"type": "date"},
            "completion_ts": {"type": "date"},
            "duration": {"type": "float"},
            "status": {"type": "keyword"},
            "error_description": {"type": "text"}
        }
    }
}


async def ensure_jobs_index(client: AsyncOpenSearch) -> None:
    if await client.indices.exists(index=JOBS_INDEX):
        return
    try:
        await client.indices.create(index=JOBS_INDEX, body=JOBS_BODY)
    except RequestError as e:
        if e.error != "resource_already_exists_exception":
            raise
