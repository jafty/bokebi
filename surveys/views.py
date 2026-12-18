from django.conf import settings
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods, require_safe

from contacts.clock import SystemClock
from contacts.repositories import DjangoHelpRepository
from domain.use_cases import RequestHelp

from .forms import HelpForm
from .session import confirmation, read_help, start_help, valid_confirmation

PUBLIC_HOME = "https://www.bokebi.fr/"
MESSAGES = (
    ("Faire connaître Bokebi", "J’ai découvert Bokebi, une initiative gratuite à Toulouse qui aide les gens quand ils ont des problèmes au travail. Je me suis dit que ça pourrait t’intéresser."),
    ("Ouvrir la discussion", "Je me demandais comment tu vivais les choses au travail en ce moment. J’ai trouvé une initiative qui peut nous aider à faire le point si ça t’intéresse."),
    ("Proposer d’agir ensemble", "Est-ce que ça te dirait qu’on parle ensemble de nos conditions de travail ? On pourrait aussi rencontrer Bokebi pour voir ce qu’on peut faire."),
)


@require_safe
def home(request):
    return render(request, "home.html")


@require_safe
def information_page(request, page):
    titles = {
        "legal": "Mentions légales", "privacy": "Confidentialité",
        "ethics": "Nos engagements", "contact": "Contact",
    }
    if page not in titles:
        raise Http404
    return render(request, f"information/{page}.html", {"title": titles[page]})


@require_safe
def share(request):
    return render(request, "share.html", {"invitations": MESSAGES, "public_home": PUBLIC_HOME})


@require_safe
def checklist(request):
    return render(request, "checklist.html")


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def retired(request, legacy):
    return render(request, "retired.html", status=410)


@never_cache
@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
def help_form(request):
    if settings.BOKEBI_PAUSED:
        return render(request, "paused.html", status=503)
    if request.method == "GET":
        return render(request, "help_form.html", {"form": HelpForm(), "flow": start_help(request)})

    form = HelpForm(request.POST)
    token = request.POST.get("flow", "")
    request_id = read_help(request, token)
    if request_id is None:
        form.add_error(None, "Le formulaire a expiré. Vérifie tes choix et envoie ta demande à nouveau.")
        token = start_help(request)
    elif form.is_valid():
        RequestHelp(DjangoHelpRepository(), SystemClock()).execute(
            request_id, form.cleaned_data["email"], form.cleaned_data["situations"],
        )
        return redirect("help-sent", token=confirmation(request))
    return render(request, "help_form.html", {"form": form, "flow": token}, status=400)


@never_cache
@require_safe
def help_sent(request, token):
    if not valid_confirmation(request, token):
        raise Http404
    return render(request, "help_sent.html")
