terraform {
  required_version = ">= 1.6"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }
}
provider "azurerm" {
  features {}
  resource_provider_registrations = "none"
}
variable "enabled" {
  description = "Opt in only after cost and change approval"
  type        = bool
  default     = false
}
variable "owner" {
  type    = string
  default = "cloudpulse-demo"
}
variable "location" {
  type    = string
  default = "eastus"
}
variable "suffix" {
  type        = string
  default     = ""
  description = "Unique lower-case letters and digits for the approved test deployment"
}
module "demo" {
  count    = var.enabled ? 1 : 0
  source   = "../modules/azure"
  owner    = var.owner
  suffix   = var.suffix
  location = var.location
}
output "group" {
  value = one(module.demo[*].group)
}
