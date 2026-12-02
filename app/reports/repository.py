from opensearchpy import AsyncOpenSearch

from app.jobs.model import JOBS_INDEX


class ReportRepository:
    def __init__(self, client: AsyncOpenSearch):
        self.client = client

    async def completed_per_hour_and_day(self, interval: str, fmt: str) -> list[dict]:
        res = await self.client.search(
            index=JOBS_INDEX,
            body={
                "size": 0,
                "query": {
                    "bool": {"filter": [{"term": {"status": "COMPLETED"}}]}
                },
                "aggs": {
                    "buckets": {
                        "date_histogram": {
                            "field": "completion_ts",
                            "calendar_interval": interval,
                            "format": fmt,
                            "time_zone": "UTC",
                            "min_doc_count": 1
                        }
                    }
                }
            }
        )
        return [
            {"period": b["key_as_string"], "count": b["doc_count"]}
            for b in res["aggregations"]["buckets"]["buckets"]
        ]

    async def last_7_days_by_status(self) -> list[dict]:
        res = await self.client.search(
            index=JOBS_INDEX,
            body={
                "size": 0,
                "query": {
                    "bool": {
                        "filter": [{"range": {"added_ts": {"gte": "now-6d/d", "lte": "now"}}}]
                    }
                },
                "aggs": {
                    "days": {
                        "date_histogram": {
                            "field": "added_ts",
                            "calendar_interval": "day",
                            "format": "yyyy-MM-dd",
                            "time_zone": "UTC",
                            "min_doc_count": 1,
                        },
                        "aggs": {"by_status": {"terms": {"field": "status", "size": 20}}},
                    }
                },
            },
        )
        return [
            {
                "period": day["key_as_string"],
                "counts": {s["key"]: s["doc_count"] for s in day["by_status"]["buckets"]},
            }
            for day in res["aggregations"]["days"]["buckets"]
        ]
