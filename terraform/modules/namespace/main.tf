resource "kubernetes_namespace_v1" "namespace" {
  metadata {
    name = var.namespace

    labels = {
      application = var.application_name
      environment = var.environment
      managed_by  = "terraform"
    }
  }
}
