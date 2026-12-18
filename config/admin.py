from django.contrib.admin.apps import AdminConfig


class BokebiAdminConfig(AdminConfig):
    default_site = "config.admin_site.BokebiAdminSite"
