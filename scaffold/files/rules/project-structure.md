# Project and feature folder structure

Decision: **one folder per part (backend, frontend), and inside each part one folder per feature** (feature-first, also called vertical slices). A feature is a business capability such as `auth` (login, logout, sessions) or `messages`; its code, schemas and tests sit together, so it can be found, reviewed, tested and removed as a unit. Do not group by technical layer across the whole app (one big `controllers/`, one big `models/`).

```
backend/                      own manifest (pyproject.toml or requirements.txt), ruff/pytest config, .env.example, .venv
  main.py                     entry point at the backend root: wiring only, no business rules
  app/
    config.py                 settings
    shared/                   used by two or more features: db, security, errors, logging
    features/
      auth/                   the login feature
        router.py             HTTP layer, thin: parse, call the service, return
        service.py            business rules
        repository.py         data access
        schemas.py            request/response models (validated)
        models.py             persistence models
  migrations/
  tests/
    features/auth/            test_login_api.py, test_login_service.py ... mirrors the feature folder
frontend/                     own package.json, tsconfig/lint config, .env.example
  src/
    app/                      routing, providers, app shell
    shared/                   UI kit, API client, helpers used by two or more features
    features/
      auth/
        components/  hooks/  api.ts  types.ts
        index.ts              the feature's public surface: other code imports only from here
        (tests next to the code: *.test.ts(x))
```

Rules
- **Name** the folder after the business noun (`auth`, `messages`), never a ticket id or a verb. The feature id (`FEAT-001`) names its record in `docs/features/`, which lists the code folders it touched. A feature that spans both parts uses the same folder name in backend and frontend.
- **Dependencies point inward**: a feature may import `shared/`, and another feature only through its public surface (`service.py` functions / `index.ts`), never its internals. No circular imports between features.
- **Promote, do not pre-share**: code starts inside the feature; move it to `shared/` only when a second feature needs it.
- **Backend files stay in `backend/`, frontend files in `frontend/`**: packages, config, env example, tests and scripts for a part never go in the project root. The root holds only cross-cutting files (docs, CI, the check runner).
- **Parts are independent** (commit and deploy one without the other): backend and frontend never import each other's code and share no files. The frontend reaches the backend only through its HTTP API; the contract lives in `docs/project/api/`, not as shared code. Each part has its own env example, tests and (when the stack is chosen) its own `Dockerfile` with the part's folder as build context. One commit or pull request touches one part (message prefix `backend:` or `frontend:`); CI is path-filtered per part. Verify a single part locally with `npm run check:backend` or `npm run check:frontend`.
- **Existing (brownfield) projects**: keep the layout already in use; apply feature-first folders to new features only, and say so in the design. Never reshape existing code without an approved design.
- The plan (`/write-plan`) names the feature folder and the new files per part; review checks the code landed there.
