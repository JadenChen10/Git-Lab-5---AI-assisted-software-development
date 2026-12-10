# LLMOps Assignment 3: Deploying and Operating an LLM Service

This assignment builds on PromptOps and ModelOps by turning a lightweight Hugging Face model into a small, testable inference service.

## Objective

You will practice the operational lifecycle:

```text
Model -> Inference Application -> API -> Testing -> Container -> Health/Metrics
```

The goal is an understandable local service, not a production-scale platform. The instructor-selected model is configured as `sshleifer/tiny-gpt2` in `src/config.py`.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
make install
```

## Test-Driven Workflow

The starter repository contains real tests and incomplete functions marked `# TODO: STUDENT IMPLEMENT`. Run the tests first; they should fail meaningfully before the TODOs are completed.

```bash
make test
```

For each failure, find the related TODO, ask GitHub Copilot for help, implement and review the change, and run the tests again. Model tests use fakes so ordinary unit tests do not download or execute the Hugging Face model.

## Commands

```bash
make install
make test
make lint
make check
make run
make build
```

Run `make check` and `make build` before submitting. The Docker image can be started with:

```bash
docker run -p 8000:8000 llmops-assignment-3
```

## Local API Checks

With `make run` running in another terminal:

```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"text":"The database connection is failing."}'
curl http://localhost:8000/metrics
```

## Assignment Tasks

Complete the TODOs in configuration, model loading and inference, service validation, FastAPI endpoints, request handling, and metrics. Load the model once at application lifetime rather than once per request. Keep model logic in `src/model.py`, application behavior in `src/service.py`, and HTTP concerns in `src/api.py`.

## Operational Analysis

Add your answers below after implementing the service:

1. Why should the model be loaded once rather than for every request?
2. Why is a health endpoint useful?
3. What should happen when inference fails?
4. Why should application logic be separated from the API layer?
5. What metrics would you monitor in a real production LLM service?
6. What limitations does this simple service have?

### Answers

1. **Load once.** Loading reads weights from disk (or downloads them) and
   builds the model in memory, which takes far longer than one inference.
   Loading per request would add that cost to every call and waste memory.
   This service loads the model in the FastAPI `lifespan` hook at startup and
   reuses the cached `_model` and `_tokenizer` in `src/model.py`.
2. **Health endpoint.** `/health` lets load balancers, Docker or Kubernetes
   and monitoring tools check that the process is up without running
   inference. It also reports `model_loaded`, so operators can tell whether
   the service is ready to serve predictions.
3. **When inference fails.** The service should not crash or leak internal
   details. Invalid input returns `422` with a clear message. An unexpected
   model error is logged with its stack trace for operators, and the client
   gets a generic `500 {"detail": "inference failed"}`. The request still
   counts toward metrics so failures stay visible.
4. **Separate layers.** `src/model.py` handles the model, `src/service.py`
   handles validation and the response shape, and `src/api.py` handles HTTP.
   Each layer can be tested on its own with fakes (the tests never load the
   real model), the model can change without touching endpoints, and the same
   service logic could be reused by a CLI or a batch job.
5. **Production metrics.** Request rate, error rate by status code, latency
   percentiles (p50, p95, p99) rather than only the average, time to first
   token, input and output token counts, throughput (tokens per second),
   queue depth and concurrency, CPU/GPU and memory use, model load time, and
   quality signals such as user feedback or output safety checks.
6. **Limitations.** `sshleifer/tiny-gpt2` produces meaningless text. Metrics
   live in process memory, reset on restart and are not shared across
   workers. Requests are handled one generation at a time with no batching,
   streaming, timeout, rate limiting or authentication. There is no request
   logging or tracing, and the Docker image downloads the model at startup
   instead of shipping it.

## Copilot Policy

GitHub Copilot may help with FastAPI, Pydantic, mocking, error handling, Docker, debugging, and Ruff. You remain responsible for understanding, reviewing, and testing the generated code.
