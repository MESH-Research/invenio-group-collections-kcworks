#
# This file is part of the invenio-group-collections-kcworks package.
# Copyright (C) 2026, MESH Research.
#
# invenio-group-collections-kcworks is free software; you can redistribute it
# and/or modify it under the terms of the MIT License; see LICENSE file for
# more details.

"""Tests for the WordPress group-collection association callback."""

import pytest
import requests
from invenio_access.permissions import system_identity

from invenio_group_collections_kcworks.client import CommonsGroupMetadataClient
from invenio_group_collections_kcworks.errors import (
    WordPressAssociationHTTPError,
    WordPressAssociationSkippedError,
)
from invenio_group_collections_kcworks.proxies import (
    current_group_collections_service as current_collections,
)
from invenio_group_collections_kcworks.service import GroupCollectionsService
from invenio_group_collections_kcworks.types import WordPressAssociationResult

_WP_URL = "https://hcommons-dev.org/wp-json/idms/update-works-association"
_AVATAR_URL = (
    "https://hcommons-dev.org/app/plugins/buddypress/bp-core/images/mystery-group.png"
)


def _make_remote_group(group_id: str, name: str, slug: str) -> dict:
    """Build a minimal Profiles group metadata payload for tests.

    Returns:
        Dict matching the Profiles group metadata shape.
    """
    return {
        "id": group_id,
        "name": name,
        "slug": slug,
        "url": f"https://hcommons-dev.org/groups/{slug}/",
        "visibility": "public",
        "description": f"Description for {name}",
        "avatar": _AVATAR_URL,
        "groupblog": "",
        "upload_roles": ["member", "moderator", "administrator"],
        "moderate_roles": ["moderator", "administrator"],
    }


def _mock_profiles_group(app, requests_mock, group_id: str, payload: dict) -> None:
    """Stub Profiles group GET and placeholder avatar fetch."""
    base_url = app.config["GROUP_COLLECTIONS_METADATA_ENDPOINTS"]["knowledgeCommons"][
        "url"
    ]
    requests_mock.get(base_url + group_id, json=payload)
    requests_mock.get(_AVATAR_URL, status_code=404)


def _stub_result(group_id: str, status: int) -> WordPressAssociationResult:
    """Build a successful stub result for monkeypatched client calls.

    Returns:
        A `WordPressAssociationResult` marked as successful.
    """
    return WordPressAssociationResult(
        ok=True,
        skipped=False,
        group_id=group_id,
        status=status,
        status_code=200,
        data={"kcworks-enable": status},
        error=None,
    )


def test_send_works_association_success(app, monkeypatch, requests_mock):
    """POSTs Bearer token and JSON body and returns parsed WordPress data."""
    monkeypatch.setitem(
        app.config, "GROUP_COLLECTIONS_WORDPRESS_ASSOCIATION_URL", _WP_URL
    )
    monkeypatch.setenv("COMMONS_WORDPRESS_API_TOKEN", "wp-test-secret")
    adapter = requests_mock.post(
        _WP_URL,
        status_code=200,
        json={
            "message": "works association updated",
            "group_id": 1004290,
            "kcworks-enable": 1,
        },
    )

    result = CommonsGroupMetadataClient.send_works_association_to_wordpress(
        "1004290", status=1
    )

    assert result["ok"] is True
    assert result["skipped"] is False
    assert result["status_code"] == 200
    assert result["error"] is None
    assert result["data"] == {
        "message": "works association updated",
        "group_id": 1004290,
        "kcworks-enable": 1,
    }
    assert adapter.call_count == 1
    req = adapter.last_request
    assert req.headers["Authorization"] == "Bearer wp-test-secret"
    assert req.json() == {"group_id": 1004290, "status": 1}


def test_send_works_association_skips_when_url_unset(app, monkeypatch, requests_mock):
    """Raises WordPressAssociationSkippedError when URL config is empty."""
    monkeypatch.setitem(app.config, "GROUP_COLLECTIONS_WORDPRESS_ASSOCIATION_URL", "")
    monkeypatch.setenv("COMMONS_WORDPRESS_API_TOKEN", "wp-test-secret")

    with pytest.raises(WordPressAssociationSkippedError):
        CommonsGroupMetadataClient.send_works_association_to_wordpress(
            "1004290", status=1
        )

    assert requests_mock.call_count == 0


def test_send_works_association_skips_when_token_unset(app, monkeypatch, requests_mock):
    """Raises WordPressAssociationSkippedError when the token is unset."""
    monkeypatch.setitem(
        app.config, "GROUP_COLLECTIONS_WORDPRESS_ASSOCIATION_URL", _WP_URL
    )
    monkeypatch.delenv("COMMONS_WORDPRESS_API_TOKEN", raising=False)

    with pytest.raises(WordPressAssociationSkippedError):
        CommonsGroupMetadataClient.send_works_association_to_wordpress(
            "1004290", status=1
        )

    assert requests_mock.call_count == 0


def test_send_works_association_http_error_raises(app, monkeypatch, requests_mock):
    """Raises WordPressAssociationHTTPError with status and snippet on non-2xx."""
    monkeypatch.setitem(
        app.config, "GROUP_COLLECTIONS_WORDPRESS_ASSOCIATION_URL", _WP_URL
    )
    monkeypatch.setenv("COMMONS_WORDPRESS_API_TOKEN", "wp-test-secret")
    requests_mock.post(_WP_URL, status_code=500, text="internal error")

    with pytest.raises(WordPressAssociationHTTPError) as exc_info:
        CommonsGroupMetadataClient.send_works_association_to_wordpress(
            "1004290", status=0
        )

    assert exc_info.value.status_code == 500
    assert exc_info.value.body == "internal error"


def test_send_works_association_network_error_raises(app, monkeypatch, requests_mock):
    """Propagates requests.RequestException on network errors."""
    monkeypatch.setitem(
        app.config, "GROUP_COLLECTIONS_WORDPRESS_ASSOCIATION_URL", _WP_URL
    )
    monkeypatch.setenv("COMMONS_WORDPRESS_API_TOKEN", "wp-test-secret")
    requests_mock.post(_WP_URL, exc=requests.exceptions.ConnectionError("unreachable"))

    with pytest.raises(requests.exceptions.ConnectionError):
        CommonsGroupMetadataClient.send_works_association_to_wordpress(
            "1004290", status=1
        )


@pytest.mark.parametrize(
    ("group_id", "status"),
    [
        ("1004290", 2),
        ("1004290", -1),
        ("not-a-number", 1),
    ],
)
def test_send_works_association_invalid_args_raise(
    app, monkeypatch, requests_mock, group_id, status
):
    """Raises ValueError on invalid status or non-numeric group id."""
    monkeypatch.setitem(
        app.config, "GROUP_COLLECTIONS_WORDPRESS_ASSOCIATION_URL", _WP_URL
    )
    monkeypatch.setenv("COMMONS_WORDPRESS_API_TOKEN", "wp-test-secret")

    with pytest.raises(ValueError):
        CommonsGroupMetadataClient.send_works_association_to_wordpress(
            group_id, status=status
        )

    assert requests_mock.call_count == 0


def test_send_wordpress_association_signal_catches_errors_best_effort(
    app, monkeypatch, requests_mock
):
    """Service wrapper converts client exceptions into WordPressAssociationResult."""
    monkeypatch.setitem(app.config, "GROUP_COLLECTIONS_WORDPRESS_ASSOCIATION_URL", "")
    skipped = GroupCollectionsService._send_wordpress_association_signal("1004290", 1)
    assert skipped["ok"] is False
    assert skipped["skipped"] is True
    assert skipped["status_code"] is None

    monkeypatch.setitem(
        app.config, "GROUP_COLLECTIONS_WORDPRESS_ASSOCIATION_URL", _WP_URL
    )
    monkeypatch.setenv("COMMONS_WORDPRESS_API_TOKEN", "wp-test-secret")

    requests_mock.post(_WP_URL, status_code=500, text="internal error")
    http_err = GroupCollectionsService._send_wordpress_association_signal("1004290", 0)
    assert http_err["ok"] is False
    assert http_err["skipped"] is False
    assert http_err["status_code"] == 500
    assert http_err["error"] is not None
    assert "internal error" in http_err["error"]

    requests_mock.post(_WP_URL, exc=requests.exceptions.ConnectionError("unreachable"))
    net_err = GroupCollectionsService._send_wordpress_association_signal("1004290", 1)
    assert net_err["ok"] is False
    assert net_err["status_code"] is None
    assert net_err["error"] is not None

    bad_arg = GroupCollectionsService._send_wordpress_association_signal(
        "not-a-number", 1
    )
    assert bad_arg["ok"] is False
    assert bad_arg["skipped"] is False
    assert bad_arg["error"] is not None


def test_service_create_and_delete_call_wordpress_callback(
    app,
    db,
    search_clear,
    location,
    create_communities_custom_fields,
    admin,
    monkeypatch,
    requests_mock,
):
    """Service create attaches a status=1 result; delete sends status=0."""
    group_id = "2001001"
    payload = _make_remote_group(group_id, "WP Callback Group", "wp-cb-group")
    _mock_profiles_group(app, requests_mock, group_id, payload)

    calls: list[tuple[str, int]] = []

    def _record(commons_group_id: str, status: int, *, timeout: int = 15):
        calls.append((commons_group_id, status))
        return _stub_result(commons_group_id, status)

    monkeypatch.setattr(
        CommonsGroupMetadataClient,
        "send_works_association_to_wordpress",
        staticmethod(_record),
    )

    created = current_collections.create(system_identity, group_id, "knowledgeCommons")
    assert calls == [(group_id, 1)]
    assert created.wordpress_association["ok"] is True
    assert created.wordpress_association["status"] == 1

    calls.clear()
    current_collections.delete(
        system_identity,
        created.collection.data["slug"],
        "knowledgeCommons",
        group_id,
    )
    assert calls == [(group_id, 0)]


def test_service_associate_and_transfer_attach_wordpress_results(
    app,
    db,
    search_clear,
    location,
    create_communities_custom_fields,
    minimal_community_factory,
    monkeypatch,
    requests_mock,
):
    """Associate attaches a status=1 result; transfer attaches old and new results."""
    old_group_id = "2001002"
    new_group_id = "2001003"
    _mock_profiles_group(
        app,
        requests_mock,
        old_group_id,
        _make_remote_group(old_group_id, "WP Assoc Old", "wp-assoc-old"),
    )
    _mock_profiles_group(
        app,
        requests_mock,
        new_group_id,
        _make_remote_group(new_group_id, "WP Assoc New", "wp-assoc-new"),
    )

    community = minimal_community_factory(slug="unlinked-wp-cb-coll")

    calls: list[tuple[str, int]] = []

    def _record(commons_group_id: str, status: int, *, timeout: int = 15):
        calls.append((commons_group_id, status))
        return _stub_result(commons_group_id, status)

    monkeypatch.setattr(
        CommonsGroupMetadataClient,
        "send_works_association_to_wordpress",
        staticmethod(_record),
    )

    associated = current_collections.associate(
        system_identity,
        community.data["slug"],
        old_group_id,
        "knowledgeCommons",
    )
    assert calls == [(old_group_id, 1)]
    assert associated.wordpress_association["status"] == 1

    calls.clear()
    transferred = current_collections.transfer(
        system_identity,
        community.data["slug"],
        new_group_id,
        "knowledgeCommons",
        old_commons_group_id=old_group_id,
        old_commons_instance="knowledgeCommons",
    )
    assert calls == [(old_group_id, 0), (new_group_id, 1)]
    assert transferred.wordpress_association["old_group"]["status"] == 0
    assert transferred.wordpress_association["new_group"]["status"] == 1
