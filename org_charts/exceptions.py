"""Exception hierarchy for org-charts."""

from __future__ import annotations


class OrgChartsError(Exception):
    """Base class for all org-charts errors."""


class ImageLoadError(OrgChartsError):
    """Raised when an input image cannot be resolved or is not a valid image."""


class OrgChartExtractionError(OrgChartsError):
    """Raised when LLM extraction fails after all retry attempts."""
