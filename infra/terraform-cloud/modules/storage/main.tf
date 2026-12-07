
# Volumen EBS para almacenamiento persistente
resource "aws_ebs_volume" "data" {
  availability_zone = var.availability_zone

  size      = 2
  type      = "gp3"
  encrypted = true

  tags = {
    Name = "${var.project_name}-data"
  }
}

# Conectar el volumen a la instancia EC2
resource "aws_volume_attachment" "data" {
  device_name = "/dev/sdf"

  volume_id   = aws_ebs_volume.data.id
  instance_id = var.instance_id
}
