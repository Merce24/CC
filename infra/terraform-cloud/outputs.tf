
output "ec2_instance_id" {
  description = "Identificador de la instancia EC2"
  value       = module.compute.instance_id
}

output "ec2_public_ip" {
  description = "Direccion IPv4 publica de la instancia"
  value       = module.compute.public_ip
}

output "ebs_volume_id" {
  description = "Identificador del volumen persistente EBS"
  value       = module.storage.volume_id
}

output "ebs_volume_size" {
  description = "Capacidad del volumen EBS en GiB"
  value       = module.storage.volume_size
}
