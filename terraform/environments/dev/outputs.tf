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
  value = data.google_container_cluster.existing.name
}

output "namespace" {
  value = var.namespace_required ? module.namespace[0].namespace : null
}
