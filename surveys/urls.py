from django.urls import path

from . import views

urlpatterns = [
    path("informations/<str:page>/", views.information_page, name="information-page"),
    path("aide/", views.help_form, name="request-help"),
    path("aide/<str:token>/confirmation/", views.help_sent, name="help-sent"),
    path("partager/", views.share, name="share"),
    path("faire-le-point/", views.checklist, name="checklist"),
    path("s/<path:legacy>", views.retired, name="retired-survey"),
    path("surveys/<path:legacy>", views.retired),
    path("aide/<str:legacy>/partage/", views.retired),
    path("aide/<str:legacy>/lien/", views.retired),
]
