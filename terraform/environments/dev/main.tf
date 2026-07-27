data "google_container_cluster" "existing" {
  name     = var.existing_gke_cluster_name
  location = var.location
  project  = var.project_id
}

module "bucket" {
  count = var.bucket_required ? 1 : 0

  source = "../../modules/bucket"

  project_id  = var.project_id
  bucket_name = var.bucket_name
  location    = var.location
}

module "bigquery" {
  count = var.bigquery_required ? 1 : 0

  source = "../../modules/bigquery"

  project_id = var.project_id
  dataset_id = var.dataset_id
  location   = var.location
}

module "service_account" {
  count = var.service_account_required ? 1 : 0

  source = "../../modules/service_account"

  project_id         = var.project_id
  application_name   = var.application_name
  service_account_id = var.service_account_id
}

module "iam" {
  count = var.service_account_required ? 1 : 0

  source = "../../modules/iam"

  project_id            = var.project_id
  service_account_email = module.service_account[0].service_account_email
  role                  = var.role
}

module "namespace" {
  count = var.namespace_required ? 1 : 0

  source = "../../modules/namespace"

  application_name = var.application_name
  namespace        = var.namespace
  environment      = var.environment
}
