# Changes

## Version 1.2.0 (2026-12-23)

- **Feature**: Send API signals to KC WordPress when associating a collection
  with a group (initiated from the KCWorks end). Allows WP to be aware of the
  associated collection. This depends on a yet-to-be-deployed
  knowledge-commons-wordpress PR for the WP endpoint that receives the signals.

## Version 1.1.2 (2026-12-18)

- **Security**: Ensure transitive orjson dependency is excluded.

## Version 1.1.1 (2026-12-17)

- **Testing**
  - **config**: Update pytest fixture registration.
  - **users**: add memberships to user fixture profile shape

## Version 1.1 (2026-11-26)

- **Feature**: associate or transfer existing group collection
  - Until now it has only been possible to link a new community to a KC group.
    This updat3e introduces the ability to associate existing communities with
    KC groups and to transfer that association between groups. These actions are
    exposed through new API endpoints and protected by a combination of OAuth
    scopes, KC group role, KCWorks role, and in some cases role in an existing
    KCWorks collection.
  - The version also includes tests for the new functionality, as well as a
    reorganization of the package's test suite. It can now run either
    stand-alone or as part of the central KCWorks test suite (as with our other
    extension submodules.)

## Version 1.0

- Introduced improved role-based authentication for service methods and oauth
  token scopes for view access control.
