output "bucket_name" {
  value = var.bucket_required ? module.bucket[0].bucket_name : null
}

output "dataset_id" {
  value = var.bigquery_required ? module.bigquery[0].dataset_id : null
}

output "service_account_email" {
  value = var.service_account_required ? module.service_account[0].service_account_email : null
}

output "cluster_name" {
  value = module.gke.cluster_name
}

output "namespace" {
  value = module.namespace.namespace
}
