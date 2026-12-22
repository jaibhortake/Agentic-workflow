---
paths:
  - "**/*.py"
  - "**/migrations/**"
  - "**/alembic/**"
---

# Backend rules
- Follow the existing language version, package manager and layering (API / service / repository).
- Use type hints and validated request/response models; consistent logging and error handling.
- Schema changes need versioned migrations with rollback notes. Preserve API compatibility unless approved.
- Document every API change in `docs/project/api/`, one file per surface.
