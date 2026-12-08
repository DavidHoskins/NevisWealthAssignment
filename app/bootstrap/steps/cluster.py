import logging
from collections.abc import Callable

from app.bootstrap.context import StartupContext
from app.bootstrap.indices import APP_AUTO_CREATE_FORM, MAPPINGS, auto_create_index_value
from app.bootstrap.opensearch import READY_STATUSES
from app.bootstrap.runner import NotReady, StartupCheckError, poll_until, request

logger = logging.getLogger(__name__)

ML_NODE_SETTING = "plugins.ml_commons.only_run_on_ml_node"
AUTO_CREATE_SETTING = "action.auto_create_index"


async def wait_for_cluster_health(context: StartupContext) -> None:
    timeout = context.settings.opensearch_startup_timeout_seconds
    logger.info("Waiting up to %s s for OpenSearch to report yellow or green", timeout)

    async def ready_status() -> str:
        status = str((await context.opensearch.cluster.health())["status"])
        if status not in READY_STATUSES:
            raise NotReady(f"cluster status {status}")
        return status

    status = await poll_until(
        ready_status, subject="OpenSearch", goal="report yellow or green", within=timeout
    )
    logger.info("OpenSearch cluster is %s", status)


async def ensure_cluster_setting(
    context: StartupContext,
    name: str,
    expected: bool | str,
    reason: str,
    rewritable: Callable[[str], object] = lambda _: False,
) -> None:
    cluster = context.opensearch.cluster
    settings = await request(
        "read the cluster settings", cluster.get_settings(params={"flat_settings": "true"})
    )
    scope = "transient" if name in settings.get("transient", {}) else "persistent"
    value = settings.get(scope, {}).get(name)
    wanted = str(expected).lower()
    if value is None:
        await request(f"set {name}", cluster.put_settings(body={"persistent": {name: expected}}))
        logger.info("Set cluster setting %s to %s", name, wanted)
    elif str(value).lower() == wanted:
        logger.info("Cluster setting %s is already %s", name, wanted)
    elif rewritable(str(value)):
        await request(f"update {name}", cluster.put_settings(body={scope: {name: expected}}))
        logger.info("Rewrote cluster setting %s (%s) from %s to %s", name, scope, value, wanted)
    else:
        raise StartupCheckError(
            f"Cluster setting {name} is {value}; expected {wanted}: {reason}. "
            f"Set it to {wanted}, or remove it so the next start sets it, and restart."
        )


async def ensure_ml_node_setting(context: StartupContext) -> None:
    await ensure_cluster_setting(
        context, ML_NODE_SETTING, False, "this single-node cluster has no dedicated ML node"
    )


def auto_create_rewritable(value: str) -> bool:
    if not APP_AUTO_CREATE_FORM.fullmatch(value):
        return False
    expected = auto_create_index_value(MAPPINGS)
    unknown = sorted(set(value.split(",")) - set(expected.split(",")))
    if unknown:
        raise StartupCheckError(
            f"Cluster setting {AUTO_CREATE_SETTING} is {value}; it denies "
            f"{', '.join(unknown)}, which this build has no mapping for (a newer build "
            f"probably wrote it). Rewriting it to {expected} would let a write to those "
            "names create an index in place of their alias. Start a build that has those "
            f"mappings, or, if they are no longer used, set it to {expected}, or remove it "
            "so the next start sets it, and restart."
        )
    return True


async def ensure_auto_create_setting(context: StartupContext) -> None:
    await ensure_cluster_setting(
        context,
        AUTO_CREATE_SETTING,
        auto_create_index_value(MAPPINGS),
        "a write to a missing alias must fail, not create an index in its place",
        rewritable=auto_create_rewritable,
    )


async def ensure_cluster_settings(context: StartupContext) -> None:
    await ensure_ml_node_setting(context)
    await ensure_auto_create_setting(context)
