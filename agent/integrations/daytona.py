import logging
import os

from daytona import CreateSandboxFromSnapshotParams, Daytona, DaytonaConfig
from langchain_daytona import DaytonaSandbox

logger = logging.getLogger(__name__)

_DEFAULT_SNAPSHOT = "daytonaio/sandbox:0.6.0"


def _snapshot_name() -> str:
    return os.getenv("DAYTONA_SNAPSHOT", _DEFAULT_SNAPSHOT)


def _create_params() -> CreateSandboxFromSnapshotParams:
    return CreateSandboxFromSnapshotParams(snapshot=_snapshot_name())


def _build_daytona_config() -> DaytonaConfig:
    """Build SDK config from env (cloud or self-hosted)."""
    api_key = os.getenv("DAYTONA_API_KEY")
    jwt_token = os.getenv("DAYTONA_JWT_TOKEN")
    organization_id = os.getenv("DAYTONA_ORGANIZATION_ID")

    kwargs: dict = {}
    if api_key:
        kwargs["api_key"] = api_key
    elif jwt_token and organization_id:
        kwargs["jwt_token"] = jwt_token
        kwargs["organization_id"] = organization_id
    else:
        raise ValueError(
            "Set DAYTONA_API_KEY, or both DAYTONA_JWT_TOKEN and DAYTONA_ORGANIZATION_ID"
        )

    api_url = os.getenv("DAYTONA_API_URL")
    if api_url:
        kwargs["api_url"] = api_url

    target = os.getenv("DAYTONA_TARGET")
    if target:
        kwargs["target"] = target

    return DaytonaConfig(**kwargs)


def configure_daytona_github_auth(sandbox: DaytonaSandbox, github_token: str) -> None:
    """Configure GitHub authentication in a Daytona sandbox.

    Sets up git credential helper to use the GitHub token for HTTPS operations.
    """
    try:
        sandbox.execute(
            f'git config --global credential.helper "!f() {{ echo \\"username=x-access-token\\"; echo \\"password={github_token}\\"; }}; f"'
        )
        sandbox.execute('git config --global url."https://github.com/".insteadOf git@github.com:')
        sandbox.execute('git config --global url."https://".insteadOf git://')
        logger.info("Configured GitHub authentication for Daytona sandbox %s", sandbox.id)
    except Exception as e:
        logger.warning("Failed to configure GitHub auth in Daytona sandbox: %s", e)


def create_daytona_sandbox(sandbox_id: str | None = None, github_token: str | None = None):
    """Create or reconnect to a Daytona sandbox.

    Args:
        sandbox_id: Optional existing sandbox ID to reconnect to.
        github_token: Optional GitHub token for git HTTPS (installation token).

    Returns:
        DaytonaSandbox instance implementing SandboxBackendProtocol.
    """
    config = _build_daytona_config()
    daytona = Daytona(config=config)

    create_timeout = float(os.getenv("DAYTONA_CREATE_TIMEOUT", "60"))

    if sandbox_id:
        sandbox = daytona.get(sandbox_id)
    else:
        sandbox = daytona.create(params=_create_params(), timeout=create_timeout)

    daytona_backend = DaytonaSandbox(sandbox=sandbox)

    if sandbox_id is None and github_token:
        configure_daytona_github_auth(daytona_backend, github_token)

    return daytona_backend
