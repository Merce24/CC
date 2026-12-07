
output "volume_id" {
  description = "Identificador del volumen EBS"
  value       = aws_ebs_volume.data.id
}

output "volume_size" {
  description = "Capacidad del volumen en GiB"
  value       = aws_ebs_volume.data.size
}
