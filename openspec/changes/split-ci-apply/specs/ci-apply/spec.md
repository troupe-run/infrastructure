## REMOVED Requirements

### Requirement: A pull request's run gets a credential only through main's pull request plan workflow
**Reason**: Moved, word for word, to the `pr-plan-routes` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `pr-plan-routes`.

### Requirement: CI tests each version of the code once
**Reason**: Moved, word for word, to the `ci-checks` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `ci-checks`.

### Requirement: A change runs the checks its paths need
**Reason**: Moved, word for word, to the `ci-checks` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `ci-checks`.

### Requirement: The guard's tests run on every OS only when what they test changes
**Reason**: Moved, word for word, to the `ci-checks` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `ci-checks`.

### Requirement: What OpenTofu can't manage is checked whenever main is planned
**Reason**: Moved, word for word, to the `oob-drift` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `oob-drift`.

### Requirement: The drift job fails on a difference or an unreadable check, and says what it checked
**Reason**: Moved, word for word, to the `oob-drift` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `oob-drift`.

### Requirement: A Python tooling dependency update isn't planned
**Reason**: Moved, word for word, to the `pr-plan-routes` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `pr-plan-routes`.

### Requirement: CI tests the merge queue's commit in full
**Reason**: Moved, word for word, to the `ci-checks` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `ci-checks`.

### Requirement: A pull request's plan isn't run again in the merge queue
**Reason**: Moved, word for word, to the `ci-checks` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `ci-checks`.

### Requirement: A commit the merge queue passed isn't tested again on main
**Reason**: Moved, word for word, to the `ci-checks` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `ci-checks`.

### Requirement: A draft pull request isn't tested or planned until it's ready
**Reason**: Moved, word for word, to the `ci-checks` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `ci-checks`.

### Requirement: The check runs its tests in parallel workers
**Reason**: Moved, word for word, to the `ci-checks` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `ci-checks`.

### Requirement: The check lints the OpenTofu configuration
**Reason**: Moved, word for word, to the `ci-checks` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `ci-checks`.

### Requirement: CI always runs tflint; a local check may go without it
**Reason**: Moved, word for word, to the `ci-checks` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `ci-checks`.

### Requirement: The check job runs the coverage and audit gates
**Reason**: Moved, word for word, to the `ci-checks` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `ci-checks`.

### Requirement: The delivery preview is a required check that reports on every run
**Reason**: Moved, word for word, to the `ci-checks` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `ci-checks`.

### Requirement: A Dependabot pull request isn't planned
**Reason**: Moved, word for word, to the `pr-plan-routes` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `pr-plan-routes`.

### Requirement: An org member's pull request plans without an approval
**Reason**: Moved, word for word, to the `pr-plan-routes` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `pr-plan-routes`.

### Requirement: A pull request that changes code waits for the owner
**Reason**: Moved, word for word, to the `pr-plan-routes` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `pr-plan-routes`.

### Requirement: A pull request that can't be routed waits for the owner
**Reason**: Moved, word for word, to the `pr-plan-routes` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `pr-plan-routes`.

### Requirement: The member route loads only providers locked on main
**Reason**: Moved, word for word, to the `pr-plan-routes` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `pr-plan-routes`.

### Requirement: The event policy that allows the pull request plan is checked for drift
**Reason**: Moved, word for word, to the `oob-drift` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `oob-drift`.

### Requirement: The drift job reads the Actions policies with a token of its own
**Reason**: Moved, word for word, to the `oob-drift` capability (split-ci-apply, #654; 2026-12-24).
**Migration**: None: the requirement is unchanged in `oob-drift`.
