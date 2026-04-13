import logging
import os

import modal
from langchain_modal import ModalSandbox

logger = logging.getLogger(__name__)

MODAL_APP_NAME = os.getenv("MODAL_APP_NAME", "open-swe")

# Define a Modal image with git and other development tools
dev_image = modal.Image.debian_slim().apt_install(
    "git",
    "curl",
    "wget",
    "build-essential",
    "python3",
    "python3-pip",
)


def configure_modal_github_auth(sandbox: ModalSandbox, github_token: str) -> None:
    """Configure GitHub authentication in a Modal sandbox.

    Sets up git credential helper to use the GitHub token for HTTPS operations.
    This allows git clone, pull, and push to work with GitHub repositories.

    Args:
        sandbox: The Modal sandbox instance to configure.
        github_token: GitHub token (installation token or PAT) to use for authentication.
    """
    try:
        # Configure git to use credential helper with the token
        # This creates a git credential helper that provides the token for github.com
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

        logger.info("Configured GitHub authentication for Modal sandbox %s", sandbox.id)
    except Exception as e:
        logger.warning("Failed to configure GitHub auth in Modal sandbox: %s", e)


def create_modal_sandbox(
    sandbox_id: str | None = None,
    github_token: str | None = None,
):
    """Create or reconnect to a Modal sandbox.

    Args:
        sandbox_id: Optional existing sandbox ID to reconnect to.
            If None, creates a new sandbox.
        github_token: Optional GitHub token to configure for git operations.
            Only used when creating a new sandbox (sandbox_id is None).

    Returns:
        ModalSandbox instance implementing SandboxBackendProtocol.
    """
    app = modal.App.lookup(MODAL_APP_NAME)

    if sandbox_id:
        sandbox = modal.Sandbox.from_id(sandbox_id, app=app)
    else:
        sandbox = modal.Sandbox.create(
            image=dev_image,
            app=app,
        )

    modal_sandbox = ModalSandbox(sandbox=sandbox)

    # Configure GitHub auth for new sandboxes
    if sandbox_id is None and github_token:
        configure_modal_github_auth(modal_sandbox, github_token)

    return modal_sandbox
