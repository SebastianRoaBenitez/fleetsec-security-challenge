output "vpc_id" {
  description = "ID de la VPC"
  value       = aws_vpc.main.id
}

output "public_subnet_ids" {
  description = "IDs de subredes publicas"
  value       = aws_subnet.public[*].id
}

output "private_subnet_ids" {
  description = "IDs de subredes privadas"
  value       = aws_subnet.private[*].id
}

output "app_security_group_id" {
  description = "Security group de la aplicacion"
  value       = aws_security_group.app.id
}

output "logs_bucket_name" {
  description = "Bucket cifrado de logs"
  value       = aws_s3_bucket.logs.id
}

output "kms_key_arn" {
  description = "ARN de la llave KMS"
  value       = aws_kms_key.main.arn
}

output "waf_web_acl_arn" {
  description = "ARN del WAF para asociarlo al ALB"
  value       = aws_wafv2_web_acl.main.arn
}

output "app_instance_profile_name" {
  description = "Instance profile con permisos minimos"
  value       = aws_iam_instance_profile.app.name
}

output "cloudtrail_name" {
  description = "Nombre del trail de auditoria"
  value       = aws_cloudtrail.main.name
}