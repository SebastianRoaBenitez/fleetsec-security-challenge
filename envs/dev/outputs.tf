output "vpc_id" {
  description = "ID de la VPC creada"
  value       = module.security_baseline.vpc_id
}

output "private_subnet_ids" {
  description = "Subredes privadas para la app y la base de datos"
  value       = module.security_baseline.private_subnet_ids
}

output "public_subnet_ids" {
  description = "Subredes publicas para el balanceador"
  value       = module.security_baseline.public_subnet_ids
}

output "app_security_group_id" {
  description = "Security group de la aplicacion"
  value       = module.security_baseline.app_security_group_id
}

output "logs_bucket_name" {
  description = "Bucket cifrado de logs y CloudTrail"
  value       = module.security_baseline.logs_bucket_name
}

output "waf_web_acl_arn" {
  description = "ARN del WAF para asociar al ALB"
  value       = module.security_baseline.waf_web_acl_arn
}
