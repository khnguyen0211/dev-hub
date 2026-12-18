"""OAuth models: the connect page's REST contract (D4.1) and the plain values the SDK adapter passes (D4.2)."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class ConnectProject(BaseModel):
    name: str
    role: Literal["owner", "member"]


class ConnectViewOut(BaseModel):
    client_name: str = Field(description="As the client registered itself: shown as text, not verified")
    redirect_host: str = Field(description="Where the browser goes after the decision, e.g. localhost:53682")
    devices: list[str] = Field(description="The user's devices; picking one connects the client on it")
    suggested_device: str | None
    projects: list[ConnectProject] = Field(description="What the device will reach: the user's projects and roles")
    expires_at: datetime


class ConnectAllowIn(BaseModel):
    device_name: str = Field(max_length=100, examples=["dev-pc"])


class ConnectRedirectOut(BaseModel):
    redirect_to: str


@dataclass(frozen=True, slots=True)
class ClientRegistrationIn:
    """What the registration handler hands over after it minted the client id."""

    client_id: str
    client_name: str | None
    redirect_uris: list[str]
    grant_types: list[str]
    metadata: dict[str, Any]


@dataclass(frozen=True, slots=True)
class AuthorizationIn:
    client_id: str
    redirect_uri: str
    redirect_uri_explicit: bool
    code_challenge: str
    state: str | None
    scopes: list[str] | None
    resource: str | None


@dataclass(frozen=True, slots=True)
class StoredCode:
    client_id: str
    redirect_uri: str
    redirect_uri_explicit: bool
    code_challenge: str
    scopes: list[str]
    resource: str
    expires_at: datetime
