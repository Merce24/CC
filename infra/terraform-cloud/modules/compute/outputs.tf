
output "instance_id" {
  description = "Identificador de EC2"
  value       = aws_instance.web.id
}

output "availability_zone" {
  description = "Zona de disponibilidad de EC2"
  value       = aws_instance.web.availability_zone
}

output "public_ip" {
  description = "IPv4 publica de EC2"
  value       = aws_instance.web.public_ip
}
