# Jobs Tracker API
THis is a FastAPI service along with OpenSearch as a backed DB. 
It manages: 
    - Customer and their jobs
    - Supports filtering
    - Sorting and Fields selection
    - Pagination
    - Reports over the jobs

## Architecture Diagram

```mermaid


sequenceDiagram
    actor Admin
    actor Staff
    participant API as FastAPI
    participant DB as OpenSearch

    Note over Admin,DB: Login (role is stored in the JWT)
    Admin->>API: POST /auth/login
    API->>DB: verify user
    API-->>Admin: JWT (role = admin)
    Staff->>API: POST /auth/login
    API->>DB: verify user
    API-->>Staff: JWT (role = staff)

    Note over Admin,DB: Admin creates a customer, then a job
    Admin->>API: POST /customers (Bearer token)
    API->>API: check permission, validate body
    API->>DB: save customer
    API-->>Admin: 201 Created (customer_id)

    Admin->>API: POST /jobs (Bearer token, customer_id)
    API->>API: check permission, validate body
    API->>DB: check customer exists, save job
    API-->>Admin: 201 Created (job_id)

    Note over Staff,DB: Staff can read only
    Staff->>API: GET /jobs (Bearer token)
    API->>DB: search jobs
    API-->>Staff: 200 jobs

    Staff->>API: POST /jobs (Bearer token)
    API-->>Staff: 403 Not enough permissions


```

# Tech Stack
- FastAPI, Pydantic
- OpenSeacch (opensearchpy["async"])
- JWT Authenticaion and Authorization
- SlowAPI (rate-limiting), fastapi-cache2 (resp caching)
- uv (dependecy management)


## Proejct structure
```
app/
    main.py
    auth/           -- login, signup
    customers/      -- router, service, repository, schema
    jobs/           -- router, service, repository, schema
    reports/        -- router, repo, schema
    utils/          -- config, security, openserach client, limiter, cache, logger
    Dockerfile
    .env
```
## Getting started

Prerequisites: Python 3.12, [uv](https://docs.astral.sh/uv/), an OpenSearch cluster.

```bash
uv sync
cp .env.example .env
uv run uvicorn app.main:app --reload
```

Docs are served at `http://localhost:8000/docs`.


### Environment variables

Set these in `.env`.
```
OPENSEARCH_HOST=<host-name>
OPENSEARCH_PORT=20579
OPENSEARCH_USER=avnadmin
OPENSEARCH_PASSWORD=<password>
JWT_SECRET=your-secret-key
LOG_LEVEL=INFO
```

Indexes (`customers`, `users`, `jobs`) are created on startup.


## Authentication


```bash
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -d "username=<username>" -d "password=<password>" | jq -r .access_token)
```

Send it on every other request:

```
Authorization: Bearer <token>
```

Role permissions (for example `jobs:read`, `jobs:create`) are embedded in the token and defined in `app/utils/security.py`.

`POST /auth/signup` always creates a `staff` user (read-only) and returns its `user_id`. An `admin` can promote or demote a user with
`PATCH /users/{user_id}` and body `{"role": "admin"}` (or `"staff"`). The change applies on that user's next login,
because permissions are embedded in the token.


### Customers
 
| Method | Path | Description |
|---|---|---|
| POST | `/customers` | Create a customer. Email must be unique (duplicate is rejected). |
| GET | `/customers` | List customers (paginated, sorted by name). |
| GET | `/customers/{id}` | Get one customer. |
| PUT | `/customers/{id}` | Replace a customer. Email must stay unique (`409`), unknown id returns `404`. |
| DELETE | `/customers/{id}` | Delete a customer. |


### Jobs
 
| Method | Path | Description |
|---|---|---|
| POST | `/jobs` | Create a job. `customer_id` must exist (`404` otherwise). `status` must be one of `PENDING`, `RUNNING`, `COMPLETED`, `ERROR` (case-insensitive). `completion_ts` is required for `COMPLETED`/`ERROR` and optional otherwise; `error_description` is required for `ERROR`. `duration` is computed from the timestamps. |
| GET | `/jobs` | Search jobs (see below). |
| GET | `/jobs/{id}` | Get one job. |
| PUT | `/jobs/{id}` | Replace a job. |
| DELETE | `/jobs/{id}` | Delete a job. |


## Searching jobs
 
`GET /jobs` accepts filters as query parameters in the form `?field=__operator__value`. Repeat a parameter to combine values.


### Operators
 
| Operator | Meaning | Applies to |
|---|---|---|
| `__is__` | equals (repeated values are OR-ed) | `status`, `customer_id`, `duration`, `added_ts` |
| `__not__` | does not equal (repeated values are excluded) | `status`, `customer_id`, `duration`, `added_ts` |
| `__gt__`, `__gte__`, `__lt__`, `__lte__` | range | `duration`, `added_ts` |

Text fields take plain values, no operator: `job_title`, `customer_name`, `country`.

- `customer_name` and `country` are resolved against the customers index first, then the matching customer ids are used to filter jobs. If no customer matches, the result is empty.
- `status` values are case-insensitive.
- Dates must be ISO 8601 (`2026-07-01` or `2026-07-01T10:00:00`).



### Other parameters
 
| Parameter | Description |
|---|---|
| `page` | Page number, default `1`. |
| `size` | Page size, default `10`, maximum `100`. |
| `fields` | Repeat to select fields, for example `fields=job_id&fields=status`. |
| `sort` | Repeat to sort. Prefix with `-` for descending, for example `sort=-added_ts`. Default is newest first. |
 
Sortable fields: `customer_id`, `job_title`, `module`, `submodule`, `status`, `added_ts`, `completion_ts`, `duration`.



### Examples
 
```bash
curl -G http://localhost:8000/jobs -H "Authorization: Bearer $TOKEN" \
  --data-urlencode "status=__is__completed" \
  --data-urlencode "status=__is__error"
 
curl -G http://localhost:8000/jobs -H "Authorization: Bearer $TOKEN" \
  --data-urlencode "customer_name=fortinet" \
  --data-urlencode "status=__is__error"
 
curl -G http://localhost:8000/jobs -H "Authorization: Bearer $TOKEN" \
  --data-urlencode "added_ts=__gte__2026-07-01" \
  --data-urlencode "added_ts=__lt__2026-07-16"
 
curl -G http://localhost:8000/jobs -H "Authorization: Bearer $TOKEN" \
  --data-urlencode "status=__not__completed" \
  --data-urlencode "sort=-duration" \
  --data-urlencode "fields=job_id" --data-urlencode "fields=status"
```
 

 ## Reports
 
| Method | Path | Description |
|---|---|---|
| GET | `/reports/completed-jobs?interval=day` | Count of COMPLETED jobs per day. |
| GET | `/reports/completed-jobs?interval=hour` | Count of COMPLETED jobs per hour. |
| GET | `/reports/jobs-by-status` | Jobs per day for the last 7 days, split by status. |
 
`completed-jobs` groups on `completion_ts`. All buckets are in UTC. Periods with no jobs are omitted.
 
```json
[
  {"period": "2026-07-03", "count": 4},
  {"period": "2026-07-04", "count": 9}
]
```
 
```json
[
  {"period": "2026-12-02", "counts": {"COMPLETED": 2, "ERROR": 1}}
]
```


## Deployment
 
### Docker
 
```bash
docker build -t jobs-customers-api .
docker run --env-file .env -p 8000:8000 jobs-customers-api
```
 
The `.env` file is not copied into the image; pass it at run time.
 

 ### Docker Compose

```bash
docker compose up --build
```

`--build` rebuilds the image from the `Dockerfile`, so use it after any code or dependency change. Settings come from `.env`.

The compose file starts a local single-node OpenSearch (security disabled, data in the `opensearch-data` volume) and the API,
which is pointed at it automatically, so no external cluster is needed. The API waits for OpenSearch to be healthy.

`docker compose up --build -d` => Build and run in the background 

`docker compose logs -f api` => Follow logs (use the service name `api`, not the image name)
