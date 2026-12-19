terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = ">= 4.0"
    }
  }
}
variable "owner" {
  type = string
}
variable "location" {
  type = string
}
variable "suffix" {
  type = string
  validation {
    condition     = can(regex("^[a-z0-9]{6,12}$", var.suffix))
    error_message = "Set suffix to a unique 6-12 character lower-case alphanumeric value."
  }
}
resource "azurerm_resource_group" "demo" {
  name     = "cloudpulse-demo-${var.suffix}"
  location = var.location
  tags     = { Environment = "demo", Owner = var.owner }
}
resource "azurerm_storage_account" "demo" {
  name                            = "cpdemo${var.suffix}"
  resource_group_name             = azurerm_resource_group.demo.name
  location                        = azurerm_resource_group.demo.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  min_tls_version                 = "TLS1_2"
  allow_nested_items_to_be_public = false
  https_traffic_only_enabled      = true
  tags                            = azurerm_resource_group.demo.tags
}
output "group" {
  value = azurerm_resource_group.demo.name
}
