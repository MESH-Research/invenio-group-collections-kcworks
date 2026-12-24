#
# This file is part of the invenio-group-collections-kcworks package.
# Copyright (C) 2024, MESH Research.
#
# invenio-group-collections-kcworks is free software; you can redistribute it
# and/or modify it under the terms of the MIT License; see
# LICENSE file for more details.


class CommonsGroupNotFoundError(Exception):
    pass


class CollectionAlreadyExistsError(Exception):
    pass


class CollectionNotFoundError(Exception):
    pass


class RoleNotCreatedError(Exception):
    pass


class CollectionNotCreatedError(Exception):
    pass


class WordPressAssociationError(Exception):
    """Base error for WordPress group-association callback failures."""


class WordPressAssociationSkippedError(WordPressAssociationError):
    """Raised when the WordPress association callback is skipped due to config."""


class WordPressAssociationHTTPError(WordPressAssociationError):
    """Raised when WordPress returns a non-2xx response for an association update."""

    def __init__(self, status_code: int, body: str) -> None:
        """Initialize with HTTP status code and response snippet.

        Args:
            status_code: Non-2xx HTTP status code returned by WordPress.
            body: Truncated response body snippet.
        """
        self.status_code = status_code
        self.body = body
        super().__init__(f"WordPress association HTTP {status_code}: {body}")
