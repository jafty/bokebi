from itertools import islice

from django import forms

from domain.entities import Situation

GROUPS = (
    ("Salaire et horaires", (
        (Situation.WAGES, "Mon salaire est incomplet, en retard ou impayé."),
        (Situation.OVERTIME, "Certaines de mes heures ne sont ni payées ni récupérées."),
        (Situation.SCHEDULE, "Mon planning change au dernier moment."),
        (Situation.BREAKS, "Je ne peux pas prendre mes pauses normalement."),
    )),
    ("Conditions de travail", (
        (Situation.WORKLOAD, "On manque de personnel ou j’ai trop de travail."),
        (Situation.PRESSURE, "Je subis des pressions, des humiliations ou un manque de respect."),
        (Situation.DIFFICULT_TASKS, "On me demande de faire des choses qui me mettent en difficulté."),
    )),
    ("Contrat et responsabilités", (
        (Situation.RESPONSIBILITIES, "J’ai plus de responsabilités sans augmentation de salaire."),
        (Situation.CONTRACT, "J’ai un problème avec mon contrat ou mon départ."),
    )),
    ("Autre situation", (
        (Situation.OTHER, "C’est autre chose ou j’aimerais simplement en parler."),
    )),
)

SITUATIONS = {key: label for _, choices in GROUPS for key, label in choices}


class HelpForm(forms.Form):
    situations = forms.TypedMultipleChoiceField(
        choices=GROUPS, coerce=Situation, required=False, widget=forms.CheckboxSelectMultiple,
        error_messages={"invalid_choice": "Choisis une situation de la liste ou laisse les cases vides."},
    )
    email = forms.EmailField(
        max_length=254,
        label="Ton adresse e-mail",
        help_text="Privilégie une adresse personnelle à laquelle ton employeur n’a pas accès.",
        widget=forms.EmailInput(attrs={"autocomplete": "email", "autocapitalize": "none", "spellcheck": "false"}),
        error_messages={
            "invalid": "Vérifie ton adresse e-mail.",
            "required": "Indique ton adresse e-mail pour recevoir une réponse.",
            "max_length": "Ton adresse e-mail ne doit pas dépasser 254 caractères.",
        },
    )

    def situation_groups(self):
        widgets = iter(self["situations"])
        for label, choices in GROUPS:
            yield label, list(islice(widgets, len(choices)))
