
module "network" {
  source            = "./modules/network"
  project_name      = var.project_name
  allowed_http_cidr = var.allowed_http_cidr
}


module "compute" {
  source = "./modules/compute"

  project_name      = var.project_name
  public_subnet_id  = module.network.public_subnet_id
  security_group_id = module.network.app_security_group_id
}

module "storage" {
  source = "./modules/storage"

  project_name      = var.project_name
  availability_zone = module.compute.availability_zone
  instance_id       = module.compute.instance_id
}
