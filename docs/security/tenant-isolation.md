# Docket Tenant Isolation Standards

## 1. Purpose

Establish consistent organization-level data isolation
across all Docket backend modules.

Every organization must access only its own authorized data.

## 2. Trusted Organization Context

- OrganizationContext is provided by DOC-22.
- Application use cases must obtain organization_id
  from the validated context.
- Client-supplied organization IDs must never override
  the validated context.

## 3. Repository Rules

- Every tenant-owned read must include organization_id.
- Every tenant-owned list must include organization_id.
- Search queries must be organization-scoped.
- Counts and aggregations must be organization-scoped.
- Updates and deletes must match both resource ID
  and organization ID.
- New organization-owned records must receive
  organization_id from trusted context.

## 4. Relationship Integrity

- Organization-owned records must not reference
  records belonging to another organization.
- Application-level validation is required.
- Composite foreign keys should be used where appropriate.
- Database constraints must reinforce tenant ownership.

## 5. Global Data Exceptions

The following data remains global:

- Users
- Authentication sessions
- Email verification tokens
- Password reset tokens

Workspace discovery may retrieve memberships belonging
to the authenticated user across multiple organizations.

## 6. Background Operations

- Background jobs must explicitly carry organization_id.
- Workers must validate the organization and resource
  ownership before processing.
- Request-local context must not be assumed to survive
  background execution.

## 7. Error Handling

- Inaccessible organization-owned resources must not
  expose their existence or ownership.
- Safe HTTP responses must be returned.
- Cross-organization operations must be rejected.

## 8. Architecture

- Domain: ownership rules and tenant constraints.
- Application: use cases consume OrganizationContext.
- Infrastructure: repositories enforce organization filters.
- Presentation: FastAPI dependencies provide validated context.

No global mutable organization context or implicit
unscoped repository access should be introduced.

## 9. Related Tickets

- DOC-22: Organization Context Resolution.
- DOC-23: Centralized RBAC Authorization.
- DOC-24: Tenant Isolation.
- DOC-30: Resource-Level Authorization.



## 10. Cross-Organization Relationship Integrity

Organization-owned records must not reference records
belonging to another organization.

For future tenant-owned entities, database relationships
should include organization_id as part of the foreign key.

Example:

A document belongs to an organization.

A related record references that document.

The relationship must validate both:

- document_id
- organization_id

The parent table should expose a unique constraint
on (id, organization_id).

The child table should use a composite foreign key:

ForeignKeyConstraint(
    ["document_id", "organization_id"],
    ["document.id", "document.organization_id"],
)

This ensures that the referenced document belongs
to the same organization as the child record.

Application-level validation must also be performed.

Database constraints provide an additional integrity
boundary rather than replacing application validation.

Current scope:
The existing identity schema contains global users,
organizations, and memberships. It does not yet contain
tenant-owned document or invoice relationships.

Composite tenant foreign keys will be introduced when
those resource models are implemented.


## 11. Background Operations Tenant Isolation

### Purpose

Ensure asynchronous operations cannot access or modify
data belonging to an unauthorized organization.

### 1. Job Payload

Every organization-scoped background job must explicitly
include:

- organization_id
- Resource identifier where applicable
- Job type
- Initiating user ID where applicable

Organization IDs must originate from a validated
OrganizationContext when the job is created.

### 2. Organization Validation

Before processing an organization-scoped job, the worker must:

- Retrieve the organization using organization_id.
- Verify that the organization exists.
- Reject jobs referencing nonexistent organizations.
- Never infer organization ownership from resource IDs alone.

### 3. Resource Ownership Validation

When a job processes an existing resource:

- Retrieve the resource within the requested organization.
- Verify that the resource belongs to that organization.
- Reject mismatched organization/resource relationships.
- Never process a resource using an unscoped lookup.

### 4. Database Access

- Every organization-owned query must include organization_id.
- Newly created records must inherit organization_id
  from the validated job context.
- Related records must belong to the same organization.
- Background workers must use their own database
  sessions and Unit of Work.
- Request-local database sessions and organization
  contexts must not be reused by background workers.

### 5. Authorization

- Organization ownership must be validated independently
  of the initiating HTTP request.
- User-initiated operations must preserve the initiating
  user ID where applicable.
- Operations requiring user authorization must follow
  the existing DOC-23 permission rules.
- Resource-specific checks remain subject to DOC-30.

### 6. Failure Handling

- Invalid organization IDs must stop processing.
- Resource ownership mismatches must stop processing.
- Errors must not expose another organization's data.
- Failed jobs must not partially modify another
  organization's records.

### 7. Current Project Status

The current backend does not yet implement a background
job queue or worker.

These rules establish the required security contract
for future asynchronous document and invoice processing.

Actual worker integration and automated execution tests
will be implemented when background processing is introduced.

### Related Tickets

- DOC-22: Organization Context Resolution
- DOC-23: Centralized RBAC Authorization
- DOC-24: Tenant Isolation
- DOC-30: Resource-Level Authorization