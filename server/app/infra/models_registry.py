"""Imports every module's models so `Base.metadata` is complete (Alembic, tests)."""

from app.infra.db import Base
from app.modules.activity import models as activity_models
from app.modules.builds import models as builds_models
from app.modules.devices import models as devices_models
from app.modules.files import models as files_models
from app.modules.invitations import models as invitations_models
from app.modules.oauth import models as oauth_models
from app.modules.projects import models as projects_models
from app.modules.runs import models as runs_models
from app.modules.storage import models as storage_models
from app.modules.users import models as users_models

ALL_MODELS = (
    users_models,
    oauth_models,
    devices_models,
    projects_models,
    invitations_models,
    files_models,
    builds_models,
    runs_models,
    activity_models,
    storage_models,
)
metadata = Base.metadata
