from django_otp.admin import OTPAdminAuthenticationForm, OTPAdminSite
from django_otp.plugins.otp_totp.models import TOTPDevice


class BokebiLogin(OTPAdminAuthenticationForm):
    def _chosen_device(self, user):
        # One designated device per staff account. Never accept a device ID from POST.
        return TOTPDevice.objects.select_for_update().filter(user=user, confirmed=True).order_by("-pk").first()

    def _update_form(self, user):
        # Never put the submitted password back into the response on OTP failure.
        self.fields["password"].widget.render_value = False


class BokebiAdminSite(OTPAdminSite):
    site_header = "Bokebi · Suivi des demandes"
    login_template = "admin/otp_login.html"
    login_form = BokebiLogin

    def __init__(self):
        super().__init__("admin")
