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

variable "namespace" {
  type = string
}

variable "namespace_required" {
  type = bool
}

variable "existing_gke_cluster_name" {
  description = "Existing GKE cluster used by the namespace-only demo."
  type        = string
  default     = "marketing3-dev-gke"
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

variable "bucket_name" {
  type = string
}

variable "bigquery_required" {
  type = bool
}

variable "dataset_id" {
  type = string
}

variable "service_account_required" {
  type = bool
}

variable "service_account_id" {
  type = string
}
