"""Request and response models for uploading a new dataset."""

from pydantic import BaseModel, Field

from app.schemas.analytics import DataQualityRow, DatasetInfo


class RoleInfo(BaseModel):
    key: str
    label: str
    description: str
    kind: str = Field(description="date, number or text")


class ColumnInfo(BaseModel):
    name: str
    filled_pct: float = Field(description="Share of rows that have a value")
    distinct: int
    samples: list[str]


class StatusValue(BaseModel):
    value: str
    rows: int
    group: str = Field(description="Suggested status group")


class ProfileModel(BaseModel):
    """How the columns of a file map onto the roles the analysis understands."""

    name: str = Field("Uploaded dataset", max_length=120)
    source_file: str = ""
    columns: dict[str, str] = Field(description="Role -> column name in the file")
    date_format: str | None = Field(None, description="strptime format such as %d/%m/%Y; null to detect")
    currency: str = "INR"
    labels: dict[str, str] = {}
    status_groups: dict[str, str] = Field({}, description="Raw status -> status group")
    remove_duplicates: bool = True
    ignore_columns: list[str] = []


class InspectResponse(BaseModel):
    upload_id: str
    filename: str
    rows: int
    columns: list[ColumnInfo]
    roles: list[RoleInfo]
    status_group_options: list[str]
    currency_options: list[str]
    date_format_options: list[str]
    suggestion: ProfileModel
    status_values: list[StatusValue]
    problems: list[str] = Field(description="What still has to be chosen before the file can be used")
    notes: list[str] = Field([], description="Things to know about a fetch from a store")


class StatusValuesResponse(BaseModel):
    status_values: list[StatusValue]


class ActivateRequest(BaseModel):
    upload_id: str
    profile: ProfileModel


class ActivateResponse(BaseModel):
    status: str
    dataset: DatasetInfo
    sales_rows: int
    returns_rows: int
    cancelled_rows: int
    data_quality: list[DataQualityRow]


# ---------------------------------------------------------------- store connections

class ConnectorOption(BaseModel):
    value: str
    label: str


class ConnectorField(BaseModel):
    key: str
    label: str
    kind: str = Field(description="text, secret, select or date")
    required: bool
    placeholder: str
    help: str
    default: str
    options: list[ConnectorOption]


class ConnectorInfo(BaseModel):
    key: str
    name: str
    description: str
    fields: list[ConnectorField]


class FetchRequest(BaseModel):
    connector: str = Field(description="shopify, woocommerce or url")
    config: dict[str, str] = Field(description="Values for the connector's fields")


class ConnectionStatus(BaseModel):
    """The saved store connection. Credentials are never included."""

    connected: bool
    syncing: bool
    auto_sync_choices: list[int] = Field(description="Allowed automatic sync intervals in minutes; 0 means off")
    connector: str | None = None
    connector_name: str | None = None
    source: str | None = Field(None, description="The store's address")
    connected_at: str | None = None
    last_sync_at: str | None = None
    last_sync_status: str | None = Field(None, description="ok or failed")
    last_error: str | None = None
    auto_sync_minutes: int = 0


class AutoSyncRequest(BaseModel):
    minutes: int
