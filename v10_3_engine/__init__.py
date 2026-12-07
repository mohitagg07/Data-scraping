"""V10.3 — Student-Specific Contact Enrichment & Identity Verification Engine.

Modular architecture:
- identity_resolver: Multi-attribute identity resolution and scoring.
- contact_discovery: Authorized contact discovery and ingestion.
- contact_verification: Contact format, ownership, and switchboard detection.
- source_registry: Comprehensive registry of authorized institutional and platform sources.
- consent_manager: DPDPA 2023 compliance, authorization validation, and consent auditing.
- contact_deduplication: Canonical student identity mapping and duplicate resolution.
"""
from __future__ import annotations

__version__ = "10.3.0"
