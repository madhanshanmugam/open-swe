import logging
import os

from deepagents.backends import LocalShellBackend

logger = logging.getLogger(__name__)


def configure_local_github_auth(sandbox: LocalShellBackend, github_token: str) -> None:
    """Configure GitHub authentication in a local sandbox.

    Sets up git credential helper to use the GitHub token for HTTPS operations.
    This allows git clone, pull, and push to work with GitHub repositories.
    """
    try:
        # Configure git to use credential helper with the token
        sandbox.execute(
            f'git config --global credential.helper "!f() {{ echo \\"username=x-access-token\\"; echo \\"password={github_token}\\"; }}; f"'
        )

        # Also configure git to use HTTPS instead of SSH for github.com
        sandbox.execute(
            'git config --global url."https://github.com/".insteadOf git@github.com:'
        )
        sandbox.execute(
            'git config --global url."https://".insteadOf git://'
        )

        logger.info("Configured GitHub authentication for local sandbox")
    except Exception as e:
        logger.warning("Failed to configure GitHub auth in local sandbox: %s", e)


def create_local_sandbox(sandbox_id: str | None = None, github_token: str | None = None):
    """Create a local shell sandbox with no isolation.

    WARNING: This runs commands directly on the host machine with no sandboxing.
    Only use for local development with human-in-the-loop enabled.

    The root directory defaults to the current working directory and can be
    overridden via the LOCAL_SANDBOX_ROOT_DIR environment variable.

    Args:
        sandbox_id: Ignored for local sandboxes; accepted for interface compatibility.
        github_token: Optional GitHub token for authentication. If provided,
            configures git credential helper for GitHub operations.

    Returns:
        LocalShellBackend instance implementing SandboxBackendProtocol.
    """
    root_dir = os.getenv("LOCAL_SANDBOX_ROOT_DIR", os.getcwd())

    sandbox = LocalShellBackend(
        root_dir=root_dir,
        inherit_env=True,
    )

    # Configure GitHub auth if token provided
    if github_token:
        configure_local_github_auth(sandbox, github_token)

    return sandbox
