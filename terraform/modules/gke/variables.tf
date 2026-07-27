variable "project_id" {
  description = "GCP Project ID"
  type        = string
}

variable "application_name" {
  description = "Application Name"
  type        = string
}

variable "resource_suffix" {
  type = string
}

variable "environment" {
  description = "Environment"
  type        = string
}

variable "location" {
  description = "GCP Region"
  type        = string
}
