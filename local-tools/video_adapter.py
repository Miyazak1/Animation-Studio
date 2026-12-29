"""Adapter contract. Cloud transport in cloud.py and cloud_jobs.py."""
from typing import Protocol, TypedDict, Literal, Any
from pathlib import Path

class Capabilities(TypedDict):
    engine: str
    model_version: str
    reference_roles: list[str]
    max_duration: float
    frame_rates: list[float]
    aspect_ratios: list[str]

class JobState(TypedDict):
    external_id: str
    status: Literal["queued","running","succeeded","failed","cancelled"]
    actual_params: dict[str,Any]
    cost: float | None
    currency: str | None
    error: str | None

class VideoAdapter(Protocol):
    def capabilities(self) -> Capabilities: ...
    def submit(self, manifest: Path, request_id: str) -> JobState: ...
    def poll(self, external_id: str) -> JobState: ...
    def cancel(self, external_id: str) -> JobState: ...
    def collect(self, external_id: str, results_directory: Path) -> list[Path]: ...

ROUTES = {"external":"offline-package","cloud":"confirm-per-job","local":"disabled"}
