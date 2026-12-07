# Building Reliable AI Agents

## Context
The developer has approximately nine years of backend engineering experience with TypeScript, Node.js, NestJS, PostgreSQL, distributed systems and financial systems, and is learning Python and AI Engineering. The goal is to build a reproducible portfolio experiment and publish evidence-based technical content in English for an international audience.

**Building AI applications is easy. Building reliable AI applications is engineering.**

## Research question
How do deterministic software engineering controls affect the reliability, security, latency and cost of LLM-based agents?

## Domain
A fictional refund service with synthetic customers, purchases and refund transactions. No real money or personal data. The agent interprets requests, looks up purchases and policies, proposes refunds and reports outcomes.

## Architectures
- V1: realistic baseline using an LLM, policy instructions and tool calling, with basic error handling and authenticated, isolated simulated tools.
- V2: LangGraph workflow with structured outputs, deterministic policy validation, authorization, transactional idempotency and auditing. Later add human approval, checkpoints, retries and reconciliation.
- Keep model, fixtures, policy semantics and comparable tool capabilities constant. Document unavoidable differences. Do not intentionally sabotage the baseline.

## Stack
Python 3.12, uv, LangChain, LangGraph, Pydantic, PostgreSQL, SQLAlchemy, Alembic, pytest, Ruff, Docker and GitHub Actions. Add LangSmith for tracing and evaluation. Choose an accessible LLM after verifying current official documentation, pricing and compatibility. Claude Code is a development assistant, not necessarily the application model.

## Learning and delivery
Explain AI-specific concepts using backend analogies. Work incrementally: explain the problem, alternatives, trade-offs, implementation, tests, acceptance criteria and interview takeaways. Wait for approval before major implementation. Use English for code, commits, documentation and LinkedIn; Portuguese for mentoring.

## Evidence
Use deterministic evaluators for financial effects and authorization. Use real LLM calls for model benchmarks; mocks only for deterministic tests and controlled fault injection. Version prompts, datasets, model settings and code. Report actual results, unfavorable findings, limitations and costs. Never invent measurements.

## Future scope
Human-in-the-loop, durable execution, ambiguous payment recovery, LangSmith, RAG with policy retrieval, retrieval evaluation, MCP, model comparisons and public demo. Add only when justified.
