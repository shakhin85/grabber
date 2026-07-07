"""Exceptions for the grabber core layer."""


class GrabberError(Exception):
    """Base exception for all grabber errors."""


class BackendError(GrabberError):
    """A single fetch backend failed."""

    def __init__(self, backend: str, reason: str) -> None:
        self.backend = backend
        self.reason = reason
        super().__init__(f"{backend} failed: {reason}")


class AllBackendsExhausted(GrabberError):
    """All configured fetch backends failed."""

    def __init__(self, failures: dict[str, str]) -> None:
        self.failures = failures
        detail = ", ".join(f"{name}: {reason}" for name, reason in failures.items())
        super().__init__(f"all backends exhausted ({detail})")


class ConversionError(GrabberError):
    """A local file/URI conversion via markitdown failed."""

    def __init__(self, source: str, reason: str) -> None:
        self.source = source
        self.reason = reason
        super().__init__(f"convert failed for {source}: {reason}")
