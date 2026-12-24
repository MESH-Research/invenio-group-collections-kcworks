#
# This file is part of the invenio-group-collections-kcworks package.
# Copyright (C) 2026, MESH Research.
#
# invenio-group-collections-kcworks is free software; you can redistribute it
# and/or modify it under the terms of the MIT License; see LICENSE file for
# more details.

"""Typed structures returned by group-collections operations."""

from typing import Any, NamedTuple, TypedDict

from invenio_communities.communities.services.results import CommunityItem


class WordPressAssociationResult(TypedDict):
    """Outcome of one best-effort WordPress association callback.

    Attributes:
        ok: `True` when WordPress returned an HTTP 2xx response.
        skipped: `True` when the callback was not attempted because its
            URL or token is not configured.
        group_id: The Commons group id the callback was for.
        status: `1` to enable the association, `0` to disable it.
        status_code: HTTP status returned by WordPress, or `None` if no
            response was received.
        data: Parsed JSON body on success, otherwise `None`.
        error: Short failure reason, or `None` on success.
    """

    ok: bool
    skipped: bool
    group_id: str
    status: int
    status_code: int | None
    data: Any
    error: str | None


class WordPressTransferResult(TypedDict):
    """Association callbacks sent during a group-collection transfer.

    Attributes:
        old_group: Result of the `status=0` call for the previous group, or
            `None` if no call was made.
        new_group: Result of the `status=1` call for the new group, or `None`
            if no call was made.
    """

    old_group: WordPressAssociationResult | None
    new_group: WordPressAssociationResult | None


class GroupCollectionResult(NamedTuple):
    """Result of a group-collection mutation (`create`, `associate`, `transfer`).

    Attributes:
        collection: The created or updated Invenio `CommunityItem`.
        wordpress_association: Outcome of the WordPress association callback,
            a `WordPressTransferResult` for transfers, or `None` when no
            WordPress callback applied.
    """

    collection: CommunityItem
    wordpress_association: (
        WordPressAssociationResult | WordPressTransferResult | None
    ) = None
