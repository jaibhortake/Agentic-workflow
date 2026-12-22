---
paths:
  - "**/prompts/**"
  - "**/*prompt*"
  - "**/rag/**"
  - "**/agents/**"
---

# GenAI rules
- Make model, prompt, retrieval and tool behaviour explicit and versioned; document model/prompt/embedding/index changes.
- Treat retrieved content and tool output as untrusted. Apply data minimisation and privacy controls.
- Evaluate material prompt/retrieval/model changes; track latency, token use, errors and quality where supported.
- **Approach** is `aiApproach` in `.claude/workflow.json`; follow it, and change it only through the design with the user's approval.
  - `chain` (normal chain): the code fixes the steps (prompt, retrieve, call, validate). No loop where the model chooses the next step. Each step is a plain function with its own test; the model call is one step.
  - `agentic`: the model chooses tools and when to stop. Require a hard step limit, a time and token budget, an allow-list of tools with least privilege, validation of every tool argument, logging of each step, a safe stop when a limit is hit, and evaluation of whole runs (not only single calls).
  - `hybrid`: a fixed chain; name each agentic step and apply the agentic requirements to that step only.
  - `undecided`: ask the user before designing any GenAI work.
- **Model access** is `llmGateway` in `.claude/workflow.json`.
  - `litellm`: every model call goes through the one gateway module (`app/shared/llm.py`, built on the LiteLLM library). Features never import a provider SDK (`openai`, `anthropic`, `google.*`); ruff bans them outside the gateway and `npm run check:backend` fails on a bypass. Model names, keys and endpoints come from config and environment, never from code. Pin `litellm` in the lockfile and upgrade it deliberately. Do not run the LiteLLM proxy server without a privacy review (it is another system that sees prompts).
  - `direct`: use the chosen provider's SDK, still behind one small module so features do not scatter provider calls.
  - `undecided`: ask the user before designing any GenAI work.
- Pick agentic only when the steps cannot be known in advance; otherwise a chain is simpler, cheaper and testable.
