from app.bootstrap.steps import STEPS
from app.bootstrap.steps.cluster import ensure_cluster_settings, wait_for_cluster_health
from app.bootstrap.steps.embedding_model import ensure_embedding_model
from app.bootstrap.steps.indices import ensure_indices
from app.bootstrap.steps.pipelines import ensure_ingest_pipeline, ensure_search_pipeline
from app.bootstrap.steps.remote_embedding_model import ensure_embedding_ollama_model
from app.bootstrap.steps.summary_model import ensure_summary_model


def test_the_steps_follow_the_design_order() -> None:
    assert (
        wait_for_cluster_health,
        ensure_cluster_settings,
        ensure_embedding_ollama_model,
        ensure_embedding_model,
        ensure_ingest_pipeline,
        ensure_search_pipeline,
        ensure_indices,
        ensure_summary_model,
    ) == STEPS
