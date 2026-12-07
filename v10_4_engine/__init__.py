"""V10.4 — Student-Specific Contact Enrichment, Identity Verification & Opt-In Acquisition Engine.

Modular components:
- identity_resolver: 8-attribute composite scoring engine (0-100) and resolution logic.
- contact_deduplication: Deterministic canonical candidate mapping and denominator reconciliation.
- contact_discovery: Authorized contact ingestion and multi-attribute evaluation.
- contact_verification: Format, ownership, and switchboard exclusion.
- source_registry: Channel taxonomy, feasibility registry, and platform due diligence.
- consent_manager: DPDPA 2023 purpose limitation, opt-in validation, and compliance.
- opt_in_portal: Workflow 1 — Client-facing student opt-in landing page and ingestion handler.
- college_partnerships: Workflow 2 — Institutional TPO partnership directory and outreach framework.
"""
from __future__ import annotations

__version__ = "10.4.0"
