variable "project_id" {
  type = string
}

variable "application_name" {
  type = string

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,34}$", var.application_name))
    error_message = "application_name must be 1-35 lowercase letters, numbers, or hyphens and begin with a letter."
  }
}

variable "environment" {
  type = string

  validation {
    condition     = contains(["dev", "test", "staging", "prod"], var.environment)
    error_message = "environment must be dev, test, staging, or prod."
  }
}

variable "location" {
  type = string
}

variable "role" {
  type = string
}

variable "bucket_required" {
  type = bool
}

variable "bigquery_required" {
  type = bool
}

variable "service_account_required" {
  type = bool
}
