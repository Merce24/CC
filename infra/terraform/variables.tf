
variable "db_password" {
  description = "Contrasena de PostgreSQL del laboratorio"
  type        = string
  sensitive   = true
  nullable    = false
}
