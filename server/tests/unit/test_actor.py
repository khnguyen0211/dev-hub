"""UserActor labels and the web-session rule (plan 003 D2.2, FR-10)."""

from uuid import uuid4

import pytest

from app.shared.actor import UserActor, require_web_session
from app.shared.errors import Forbidden


def _actor(device: str | None = None) -> UserActor:
    return UserActor(
        user_id=uuid4(),
        workspace_id=uuid4(),
        name="An Tran",
        email="an@example.com",
        is_admin=False,
        device_id=uuid4() if device else None,
        device_name=device,
    )


def test_label_names_user_and_device() -> None:
    assert _actor("dev-pc").label == "An Tran @ dev-pc"
    assert _actor().label == "An Tran"


def test_web_session_passes_and_device_is_refused() -> None:
    require_web_session(_actor(), "Inviting a user")
    with pytest.raises(Forbidden) as refused:
        require_web_session(_actor("dev-pc"), "Inviting a user")
    assert refused.value.details == {"reason": "web_session_required"}
    assert refused.value.cause.startswith("Inviting a user is done only in a web session")
    assert "sign in to dev-hub in a browser" in refused.value.fix
