
from opensearchpy import AsyncOpenSearch

from app.utils.config import settings


if settings.opensearch_user:
    auth = (settings.opensearch_user, settings.opensearch_password)
else:
    auth = None


client = AsyncOpenSearch(
    hosts=[{"host": settings.opensearch_host, "port": settings.opensearch_port}],
    http_auth=auth,
    use_ssl=True,
    verify_certs=True,
)

