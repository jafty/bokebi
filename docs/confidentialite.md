# Confidentialité et contrôles avant ouverture

Ce document distingue les choix du produit, les obligations générales et les vérifications propres à Bokebi. Les tests de l’application ne suffisent pas à établir la conformité du service, qui dépend aussi des pratiques humaines et des prestataires.

## Décisions de conception

- Le premier formulaire demande une adresse e-mail. Ni nom, ni entreprise, ni champ libre, ni pièce jointe. Les cases sont facultatives. La question sur la suite souhaitée se pose pendant l’échange humain. Les messages peuvent néanmoins identifier la personne, en particulier dans une petite entreprise.
- Le texte affiché avant l’envoi demande l’accord pour l’utilisation de l’adresse et des choix afin de répondre et d’assurer le suivi. Conserver la version datée de cette information avec les versions déployées pour pouvoir documenter le consentement. Le retrait est possible par la boîte de contact. Ce choix doit être vérifié au regard des traitements réels.
- Le fonctionnement sécurisé des sessions et du service relève de l’intérêt légitime envisagé. Documenter la nécessité et la mise en balance avec les risques pour les personnes. Le site utilise des cookies techniques. Le code n’intègre ni mesure d’audience ni pixel de suivi.
- Le partage utilise le même lien pour tous. Le destinataire peut identifier l’expéditeur. Toute transmission humaine à un tiers demande un accord précis, distinct et préalable. Voir le [guide des bénévoles](guide_benevoles.md).
- Les alertes techniques ne portent ni adresse de demandeur, ni situation, ni identifiant de dossier. Les échanges d’accompagnement par e-mail ou Signal ont leur propre cycle de vie.

## Données à examiner

| Espace | Points à contrôler |
| --- | --- |
| Application | Accès individuels restreints, revue des dossiers ouverts, purge automatique trente jours après clôture, traitement séparé des demandes de droits. |
| Sessions et administration | Cookies limités à une heure, sessions expirées purgées par la maintenance. Isoler les secrets TOTP, limiter et révoquer les accès. Les URL de détail dans l’administration comportent un UUID. |
| Anciens sondages | Faire l’inventaire des tables des deux générations, anciens rattachements, adresses, codes de santé, reçus et copies. Ne pas les exploiter pour rapprocher des personnes. Décider rapidement et documenter la justification et l’échéance de conservation ou d’effacement. L’arrêt du parcours ne purge pas ces archives. |
| E-mail et Signal | Vérifier les destinataires, aperçus de notifications, appareils liés, exports, sauvegardes et accès à la messagerie. Fixer un calendrier de tri et d’effacement manuel, y compris les éléments envoyés et la corbeille. |
| Journaux et alertes | Ne pas enregistrer les contenus, adresses, formulaires, secrets, cookies et URL individuelles. Contrôler aussi les erreurs de requête, outils de support, journaux de base et accès réseau chez les prestataires. Justifier les durées des traces techniques. |
| Sauvegardes | Chiffrement, accès limités, lieu de stockage, durée de rotation, délais d’effacement et réapplication des suppressions après restauration. |

## Obligations générales et vérifications à mener

Le [RGPD](https://eur-lex.europa.eu/eli/reg/2016/679/oj?locale=fr) impose notamment la minimisation, la limitation de la conservation et la sécurité adaptée aux risques. Appliquer la protection dès la conception et par défaut, tenir la documentation des traitements et examiner la nécessité d’une analyse d’impact avant un traitement susceptible d’engendrer un risque élevé (articles 5, 25, 30, 32 et 35).

1. **Responsabilité et information.** Identifier le responsable réel et ses coordonnées. Vérifier les finalités, les bases juridiques, les destinataires, les éventuels transferts, les durées ou critères, les droits et les modalités de retrait et de réclamation. Fournir l’information au moment du recueil, y compris lors d’un premier échange hors formulaire. Pour des données reçues indirectement, examiner aussi l’article 14. Voir les [conseils de la CNIL sur l’information](https://www.cnil.fr/fr/rgpd-exemples-de-mentions-dinformation).
2. **Données particulières.** Les données révélant l’appartenance syndicale ou concernant la santé relèvent de l’article 9. L’accord pour recevoir une réponse ne suffit pas à lui seul à traiter ces données. Ne pas les solliciter. Si elles arrivent spontanément, limiter immédiatement l’accès et vérifier la nécessité, la base de l’article 6 et la condition applicable de l’article 9 avant toute réutilisation. Examiner séparément le traitement d’éventuelles données d’infractions au titre de l’article 10. Solliciter un avis qualifié en cas de doute.
3. **Prestataires.** Vérifier les rôles, contrats de sous-traitance, garanties, sous-traitants ultérieurs, régions, accès support et éventuels transferts hors EEE pour Railway, Brevo, la boîte mail et les services réellement utilisés. Identifier le mécanisme de transfert applicable et l’accès aux garanties (articles 28 et 44 à 49). Une localisation européenne de la base ne suffit pas à établir l’absence de transfert.
4. **Droits et incidents.** Prévoir une réponse aux demandes de droits sans retard injustifié, en principe sous un mois, selon l’article 12. N’exiger que les éléments d’identité nécessaires. Documenter toute violation, prendre des mesures de protection et apprécier le risque. Si la notification à la CNIL est requise, agir si possible dans les 72 heures suivant la prise de connaissance. Informer les personnes en cas de risque élevé sous réserve des exceptions applicables (articles 33 et 34). Voir le [guide de sécurité de la CNIL](https://www.cnil.fr/fr/guide-de-la-securite-des-donnees-personnelles).
5. **Édition du site.** Vérifier le régime de l’éditeur au regard de l’[article 1-1 de la LCEN](https://www.legifrance.gouv.fr/loda/id/JORFTEXT000000801164/). Pour un éditeur non professionnel souhaitant préserver sa discrétion, vérifier notamment la transmission effective des éléments d’identification à l’hébergeur et les coordonnées complètes de celui-ci à publier. Faire confirmer l’articulation avec les obligations d’identification du responsable du traitement au titre du RGPD. Ne pas déduire une dispense générale de la seule activité bénévole.

Faire valider les choix juridiques en fonction du statut réel de l’initiative et des traitements hors site. Publier les coordonnées et durées vérifiées via les [paramètres de déploiement](deployment_plan.md). Revoir les informations dès que changent les prestataires, le périmètre d’intervention ou les personnes habilitées.
