"""Which model runs which job, and the other settings read from the environment."""

from __future__ import annotations

from collections.abc import Mapping

from crowspeak_engine import (
    JOB_CORRECTIONS,
    JOB_NPC,
    ProviderConfig,
    Providers,
    providers_from_config,
)

# (deployment, reasoning effort) per job: crowspeak-core/docs/models.md, December 2026.
# Re-run crowspeak-core's evals before changing these.
AZURE_MODELS = {
    JOB_NPC: ("gpt-6-luna", "none"),
    JOB_CORRECTIONS: ("gpt-6-luna", "medium"),
}

DEFAULT_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"


def _get(env: Mapping[str, str], name: str) -> str | None:
    return env.get(name, "").strip() or None


def _require(env: Mapping[str, str], *names: str) -> None:
    missing = [n for n in names if not _get(env, n)]
    if missing:
        raise ValueError(f"set these in apps/api/.env: {', '.join(missing)}")


def job_configs(env: Mapping[str, str]) -> dict[str, ProviderConfig]:
    """The provider config of each job. The API version is never set, so Azure uses the v1
    route the GPT-6 models need."""
    kind = (_get(env, "LLM_PROVIDER") or "azure").lower()
    if kind == "local":
        _require(env, "LOCAL_LLM_MODEL")
        local = ProviderConfig(
            kind="local",
            model=_get(env, "LOCAL_LLM_MODEL"),
            endpoint=_get(env, "LOCAL_LLM_BASE_URL"),
        )
        return {job: local for job in AZURE_MODELS}
    if kind != "azure":
        raise ValueError(f"unknown LLM_PROVIDER {kind!r}; expected azure or local")
    _require(env, "AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY")
    return {
        job: ProviderConfig(
            kind="azure",
            endpoint=_get(env, "AZURE_OPENAI_ENDPOINT"),
            api_key=_get(env, "AZURE_OPENAI_API_KEY"),
            model=_get(env, f"LLM_{job.upper()}_MODEL") or model,
            reasoning_effort=_get(env, f"LLM_{job.upper()}_REASONING_EFFORT") or effort,
        )
        for job, (model, effort) in AZURE_MODELS.items()
    }


def build_providers(env: Mapping[str, str]) -> Providers:
    jobs = job_configs(env)
    return providers_from_config(jobs[JOB_NPC], jobs)


def allowed_origins(env: Mapping[str, str]) -> set[str]:
    text = _get(env, "ALLOWED_ORIGINS") or DEFAULT_ORIGINS
    return {o.strip().rstrip("/") for o in text.split(",") if o.strip()}
