# SPDX-License-Identifier: Apache-2.0
"""XBPM Pilot: własne piloty z przycisków, dodatek do XBPM. Trasy są pod ``/api/x/pilot``."""

from __future__ import annotations

from typing import Any


def create(host: Any) -> Any:
    from pilot_addon.api import create_router

    return create_router(host)
