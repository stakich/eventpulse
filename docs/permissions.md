# Permissions

A person's role belongs to one organization (`Membership.role`). A role in one
organization gives no rights in another. API keys are separate (Phase 2.6).

| Action | owner | admin | member | viewer |
|---|:-:|:-:|:-:|:-:|
| View the organization and its members | yes | yes | yes | yes |
| Add, change and remove members and viewers | yes | yes | no | no |
| Appoint, demote and remove admins | yes | no | no | no |
| Transfer ownership | yes | no | no | no |
| Leave the organization | no | no | yes | yes |

An owner transfers the ownership first and is then an admin. An admin who wants
to leave is removed or demoted by the owner. Leaving is a `DELETE` of one's own
membership.

Everyone else gets 404, so the existence of an organization is not revealed.

## Exactly one owner

- The creator of an organization is its first owner.
- `owner` cannot be given, changed or removed like other roles. It only moves
  with `POST /api/v1/organizations/{id}/members/{membership_id}/transfer-ownership/`.
- In one transaction the current owner becomes `admin` and the chosen member
  becomes `owner`. The new owner must be an active member of the organization.
- The current owner confirms the transfer with their password. The new owner is
  not asked for consent.
- A user who owns an organization cannot be deleted; transfer it first.
- A partial unique constraint in PostgreSQL rejects a second owner.
- Role changes, removals and transfers lock the organization row, so a member
  cannot be removed or demoted while becoming the owner.

## Known limitations

- Members must already have an account; there are no email invitations.
- The Django admin (EventPulse staff only) can still edit memberships directly
  and remove an owner there.
- Password attempts on transfer and login are not rate limited yet (Phase 3).
