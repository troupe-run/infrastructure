variable "name" {
  description = "The repository's name in troupe-run."
  type        = string
}

variable "description" {
  type = string
}

variable "homepage_url" {
  type    = string
  default = ""
}

variable "topics" {
  type    = list(string)
  default = []
}

variable "labels" {
  description = "The repository's complete label set. Labels on GitHub that aren't listed show as removals."
  type = list(object({
    name        = string
    color       = string
    description = string
  }))
}

# Merge and feature settings (spec: repositories; required-checks design D5): rebase merges only,
# matching the ruleset, branches deleted on merge, and the unused wiki and classic projects off.
variable "allow_merge_commit" {
  type    = bool
  default = false
}

variable "allow_squash_merge" {
  type    = bool
  default = false
}

variable "allow_rebase_merge" {
  type    = bool
  default = true
}

variable "delete_branch_on_merge" {
  type    = bool
  default = true
}

variable "has_wiki" {
  type    = bool
  default = false
}

variable "has_projects" {
  type    = bool
  default = false
}

# Features each repository has only if it uses them (spec: repositories; repository-features design
# D1). The defaults are what most repositories have; a repository that differs says why.
variable "has_issues" {
  type    = bool
  default = true
}

variable "has_discussions" {
  type    = bool
  default = false
}

variable "actions_enabled" {
  description = "Whether GitHub Actions runs in the repository."
  type        = bool
  default     = true
}

# Which ruleset covers main (spec: rulesets; required-checks design D4):
#   pull-request  changes arrive by pull request, merged by rebase once the required checks pass
#   app-only      only the App in app_bypass_id changes main (.github)
#   none          no ruleset (the probe, or a repository not protected yet, which every plan reports)
variable "main_ruleset" {
  type    = string
  default = "pull-request"

  validation {
    condition     = contains(["pull-request", "app-only", "none"], var.main_ruleset)
    error_message = "main_ruleset must be pull-request, app-only or none."
  }
}

variable "required_checks" {
  description = "Checks a pull request needs before it merges, each pinned to the App that posts it (pull-request only)."
  type = list(object({
    context        = string
    integration_id = number
  }))
  default = []
}

# On only once every check the repository requires runs on merge groups, so the queue never waits
# on a check that can't report (spec: rulesets; merge-queue design D2).
variable "merge_queue" {
  description = "Pull requests reach main through a merge queue that merges by rebase, and auto-merge is on (pull-request only)."
  type        = bool
  default     = false
}

# How many queued pull requests the queue tests at once, and how long it waits for a required
# check. Sized to the repository's CI: macOS runners are shared across the org, so an entry whose
# legs wait too long for one is dropped with checks_timed_out (spec: rulesets; merge-queue-builds
# D1). GitHub refuses builds above 100 and waits outside 1-360 minutes.
variable "merge_queue_builds" {
  description = "How many queued pull requests the merge queue tests at once."
  type        = number
  default     = 5
  validation {
    condition     = var.merge_queue_builds >= 1 && var.merge_queue_builds <= 100 && floor(var.merge_queue_builds) == var.merge_queue_builds
    error_message = "merge_queue_builds must be a whole number from 1 to 100."
  }
}

variable "merge_queue_check_timeout_minutes" {
  description = "How long the merge queue waits for a required check to report before it removes the pull request."
  type        = number
  default     = 60
  validation {
    condition     = var.merge_queue_check_timeout_minutes >= 1 && var.merge_queue_check_timeout_minutes <= 360 && floor(var.merge_queue_check_timeout_minutes) == var.merge_queue_check_timeout_minutes
    error_message = "merge_queue_check_timeout_minutes must be a whole number of minutes from 1 to 360."
  }
}

# Every review conversation is resolved before a merge (spec: rulesets; review-findings-by-severity
# design D2). On everywhere, in the same apply that delivers the review that resolves its own
# must-fixes (design D8); scripts/tests/test_review_thread_resolution.py keeps it on.
variable "review_thread_resolution" {
  description = "A pull request into main merges, or joins the merge queue, only once every review conversation is resolved (pull-request only)."
  type        = bool
  default     = true
}

variable "owner_bypass" {
  description = "Org owners may bypass the ruleset on pull requests only (design D3). Off only on the probe."
  type        = bool
  default     = true
}

variable "app_bypass_id" {
  description = "A GitHub App that may push straight to main: to deliver the guard, or to commit state after a CI apply. Null: none."
  type        = number
  default     = null
}

# The repository's GitHub Pages site, deployed from Actions (spec: repositories; website-pages
# design D2). Null: Pages isn't managed here. Only the website sets it.
variable "pages" {
  description = "The repository's GitHub Pages site, deployed from Actions. Null: Pages isn't managed here."
  type = object({
    cname          = string
    https_enforced = optional(bool, true)
  })
  default = null
}
