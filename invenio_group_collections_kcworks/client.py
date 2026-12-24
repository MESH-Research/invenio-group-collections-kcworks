#
# This file is part of the invenio-group-collections-kcworks package.
# Copyright (C) 2026, MESH Research.
#
# invenio-group-collections-kcworks is free software; you can redistribute it
# and/or modify it under the terms of the MIT License; see LICENSE file for
# more details.

"""HTTP client for Commons group metadata used by group collections."""

import os
from typing import Any

import requests
from flask import current_app as app
from werkzeug.exceptions import RequestTimeout, UnprocessableEntity

from .errors import (
    CommonsGroupNotFoundError,
    WordPressAssociationHTTPError,
    WordPressAssociationSkippedError,
)
from .types import WordPressAssociationResult
from .utils import make_base_group_slug, safe_response_snippet


class CommonsGroupMetadataClient:
    """Fetch and normalize group metadata from configured Commons endpoints."""

    @staticmethod
    def fetch_group_metadata(
        commons_instance: str,
        commons_group_id: str,
        *,
        timeout: int = 15,
    ) -> dict[str, Any]:
        """GET group metadata from `GROUP_COLLECTIONS_METADATA_ENDPOINTS`.

        Args:
            commons_instance: Key in `GROUP_COLLECTIONS_METADATA_ENDPOINTS`.
            commons_group_id: Remote Commons group id.
            timeout: Request timeout in seconds.

        Returns:
            Normalized metadata dict with keys used by
            `GroupCollectionsService` (`instance_name`, `commons_group_name`,
            `commons_group_description`, `commons_group_visibility`,
            `commons_group_url`, `commons_avatar_url`, `commons_upload_roles`,
            `commons_moderate_roles`, `base_slug`, `placeholder_avatar`).

        Raises:
            CommonsGroupNotFoundError: If the remote group is missing.
            RequestTimeout: If the remote request times out.
            requests.exceptions.ConnectionError: If the remote host is
                unreachable.
            UnprocessableEntity: For other unexpected remote responses.
            KeyError: If `commons_instance` is not configured or the token
                env var name is missing from config.
        """
        api_details = app.config["GROUP_COLLECTIONS_METADATA_ENDPOINTS"][
            commons_instance
        ]
        instance_name = api_details.get("title")
        headers = {"Authorization": f"Bearer {os.environ[api_details['token_name']]}"}
        try:
            meta_response = requests.get(
                f"{api_details['url']}{commons_group_id}",
                headers=headers,
                timeout=timeout,
            )
        except requests.exceptions.Timeout:
            raise RequestTimeout(
                "Request to Commons instance for group metadata timed out"
            )
        except requests.exceptions.ConnectionError:
            raise requests.exceptions.ConnectionError(
                "Could not connect to Commons instance to fetch group metadata"
            )

        if meta_response.status_code == 200:
            raw_content = meta_response.json()
            # API may return group at top level or under "results".
            content = raw_content.get("results", raw_content)
            if not content or commons_group_id not in [
                content.get("id"),
                str(content.get("id") or ""),
            ]:
                raise CommonsGroupNotFoundError(
                    f"No such group {commons_group_id} could be found "
                    f"on {instance_name}"
                )
            commons_avatar_url = content["avatar"]
            if commons_avatar_url == api_details.get("default_avatar"):
                commons_avatar_url = None
            commons_group_name = content["name"]
            return {
                "instance_name": instance_name,
                "commons_group_name": commons_group_name,
                "commons_group_description": content["description"],
                "commons_group_visibility": content["visibility"],
                "commons_group_url": content["url"],
                "commons_avatar_url": commons_avatar_url,
                "commons_upload_roles": content["upload_roles"],
                "commons_moderate_roles": content["moderate_roles"],
                "base_slug": content.get("slug")
                or make_base_group_slug(commons_group_name),
                "placeholder_avatar": api_details.get("placeholder_avatar"),
            }

        if meta_response.status_code == 404:
            app.logger.error(
                f"Failed to get metadata for group {commons_group_id} on "
                f"{instance_name} (status={meta_response.status_code}, "
                f"body={safe_response_snippet(meta_response.text)!r})"
            )
            raise CommonsGroupNotFoundError(
                f"No such group {commons_group_id} could be found on {instance_name}"
            )

        app.logger.error(
            f"Failed to get metadata for group {commons_group_id} on "
            f"{instance_name} (status={meta_response.status_code}, "
            f"body={safe_response_snippet(meta_response.text)!r})"
        )
        raise UnprocessableEntity(
            f"Something went wrong requesting group {commons_group_id} "
            f"on {instance_name}"
        )

    @staticmethod
    def send_works_association_to_wordpress(
        commons_group_id: str,
        status: int,
        *,
        timeout: int = 15,
    ) -> WordPressAssociationResult:
        """POST to WordPress `idms/update-works-association`.

        Updates the BuddyPress `kcworks-enable` groupmeta flag when a
        collection is linked or unlinked on KCWorks. Network errors from
        `requests.post` (`requests.RequestException`) propagate to the caller.

        Args:
            commons_group_id: Remote Commons group id (numeric string).
            status: `1` to enable association, `0` to disable.
            timeout: Request timeout in seconds.

        Returns:
            A `WordPressAssociationResult` containing the HTTP status code and
            parsed JSON body on success.

        Raises:
            ValueError: If `status` is not `0` or `1`, or `commons_group_id`
                is not numeric.
            WordPressAssociationSkippedError: If the endpoint URL or
                `COMMONS_WORDPRESS_API_TOKEN` is unset.
            WordPressAssociationHTTPError: If WordPress returns a non-2xx
                HTTP response.
        """
        if status not in (0, 1):
            raise ValueError(f"invalid status {status!r}")

        url = app.config.get("GROUP_COLLECTIONS_WORDPRESS_ASSOCIATION_URL") or ""
        token = os.getenv("COMMONS_WORDPRESS_API_TOKEN")
        if not url or not token:
            raise WordPressAssociationSkippedError(
                "association URL or COMMONS_WORDPRESS_API_TOKEN is unset"
            )

        try:
            group_id_int = int(commons_group_id)
        except (TypeError, ValueError) as exc:
            raise ValueError("group_id is not numeric") from exc

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        body = {"group_id": group_id_int, "status": int(status)}

        response = requests.post(
            url,
            headers=headers,
            json=body,
            timeout=timeout,
        )

        if not (200 <= response.status_code < 300):
            raise WordPressAssociationHTTPError(
                response.status_code,
                safe_response_snippet(response.text),
            )

        try:
            data = response.json()
        except ValueError:
            data = None

        return {
            "ok": True,
            "skipped": False,
            "group_id": commons_group_id,
            "status": status,
            "status_code": response.status_code,
            "data": data,
            "error": None,
        }
