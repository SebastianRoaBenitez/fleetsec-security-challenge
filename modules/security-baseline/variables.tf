variable "project_name" {
  description = "Nombre del proyecto"
  type        = string
  default     = "fleetsec"
}

variable "environment" {
  description = "Ambiente de despliegue"
  type        = string
  default     = "dev"

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment debe ser dev, staging o prod."
  }
}

variable "vpc_cidr" {
  description = "CIDR de la VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "public_subnet_cidrs" {
  description = "CIDRs de subredes publicas"
  type        = list(string)
  default     = ["10.0.1.0/24", "10.0.2.0/24"]
}

variable "private_subnet_cidrs" {
  description = "CIDRs de subredes privadas"
  type        = list(string)
  default     = ["10.0.11.0/24", "10.0.12.0/24"]
}

variable "allowed_admin_cidr" {
  description = "IP autorizada para administracion, nunca 0.0.0.0/0"
  type        = string

  validation {
    condition     = var.allowed_admin_cidr != "0.0.0.0/0"
    error_message = "No se permite acceso administrativo desde todo Internet."
  }
}

variable "log_retention_days" {
  description = "Dias de retencion de logs"
  type        = number
  default     = 365
}

variable "aws_region" {
  description = "Region de AWS, usada en politicas KMS y logs"
  type        = string
  default     = "us-east-1"
}
variable "data_subnet_cidrs" {
  description = "CIDRs de subredes de datos, sin salida a Internet"
  type        = list(string)
  default     = ["10.0.21.0/24", "10.0.22.0/24"]
}

variable "allowed_country_codes" {
  description = "Paises permitidos por WAF (allowlist)"
  type        = list(string)
  default     = ["CO", "PE", "US"]
}
variable "alb_certificate_arn" {
  description = "ARN ACM para listener HTTPS del ALB, vacio en dev"
  type        = string
  default     = ""
}

variable "alert_email" {
  description = "Correo para alertas SNS, vacio sin suscripcion"
  type        = string
  default     = ""
}
