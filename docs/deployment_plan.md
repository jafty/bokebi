# Mettre Bokebi en service sur Railway

Cette procédure concerne une mise en service ultérieure. Les essais utilisent exclusivement des données fictives. Les opérations sur les bases, la modification des accès et la publication des coordonnées demandent une vérification par la personne responsable de l’exploitation.

## 1. Préparer l’infrastructure

- Sauvegarder séparément les deux bases PostgreSQL et tester la restauration en environnement isolé. Vérifier la région, les personnes ayant accès aux consoles, les sauvegardes et les journaux. Réserver les secrets aux seuls services nécessaires.
- Conserver les volumes existants. `DATABASE_URL` désigne la base principale des comptes, du TOTP et des sessions. `CONTACT_DATABASE_URL` désigne la base des demandes. Les deux variables doivent être présentes sur le web et la maintenance. Sans elles, Django utilise SQLite localement.
- Fixer `DEBUG=0`, une `SECRET_KEY` forte et stable, `ALLOWED_HOSTS` aux domaines servis, `CSRF_TRUSTED_ORIGINS` aux seules origines HTTPS de confiance et `BOKEBI_PUBLIC_URL=https://www.bokebi.fr`. Protéger l’accès direct au serveur. Vérifier que le proxy impose lui-même `X-Forwarded-Proto` puis activer `BOKEBI_HTTPS=1`. Tester la redirection et le certificat avant l’envoi de HSTS pour un an.
- Exécuter `python manage.py check --deploy`. Les avertissements W005 et W021 concernent l’extension de HSTS aux sous-domaines et le préchargement. Ces options restent désactivées tant que la couverture HTTPS et les conséquences pour tous les sous-domaines ne sont pas validées.
- Limiter les tentatives de connexion et les abus sur les envois au niveau du proxy, sans outil publicitaire ou captation des formulaires. Prévoir les réseaux mobiles partagés. Désactiver l’enregistrement des corps, paramètres, cookies, référents et chemins privés dans les outils d’observation. Tester avec une adresse fictive repérable. Le formatage réduit des journaux Django et des accès Gunicorn ne couvre pas les journaux du proxy, du fournisseur ou de PostgreSQL.

## 2. Vérifier l’information publiée

Les variables suivantes sont du texte public échappé. Leur modification demande un redémarrage du service. Ne pas y mettre de secret.

| Variable | À renseigner avant ouverture |
| --- | --- |
| `BOKEBI_CONTROLLER` | Identité et contact du responsable du traitement, selon le statut vérifié. Confirmer le statut d’éditeur non professionnel indiqué dans le modèle. |
| `BOKEBI_HOSTING_INFO` | Compléments sur l’hébergeur, dont téléphone, sous-traitants, lieux effectifs de traitement, transferts éventuels et accès aux garanties. Vérifier aussi la dénomination et l’adresse Railway inscrites dans les mentions légales. |
| `BOKEBI_RETENTION_INFO` | Durées ou critères effectivement appliqués à la boîte de réception, aux réponses, à Signal, aux journaux et aux sauvegardes. |
| `BOKEBI_SIGNAL_URL` | Facultatif. Lien individuel officiel du profil dédié. Laisser vide en cas de doute. |

Se reporter aux [points de contrôle de confidentialité](confidentialite.md). Vérifier que la boîte `entraide@bokebi.fr` fonctionne et que seules les personnes chargées du suivi y ont accès. Aucune valeur facultative ne remplace la vérification des informations obligatoires.

### Signal

Dans l’application, choisir un nom d’utilisateur sur un profil dédié et copier son lien de partage individuel. Seul le format `https://signal.me/#eu/` suivi des 64 caractères du lien de partage actuel est accepté. Les invitations de groupe, les liens par numéro et les liens enrichis sont écartés. Le site ne préremplit aucun message. Un lien vide ou non reconnu laisse le formulaire et le partage public disponibles.

Vérifier sur un autre appareil la conversation ouverte, le nom, l’image, la visibilité et la recherche du numéro, y compris pour un ancien contact. Examiner les appareils liés, le verrouillage, les notifications et les sauvegardes. Après changement du lien, tester le nouveau et révoquer l’ancien dans Signal si nécessaire. Retirer le lien du site ne le révoque pas. Voir [l’aide officielle Signal](https://support.signal.org/hc/fr/articles/6712070553754).

## 3. Basculer et habiliter les accès

1. Tester en préproduction les migrations sur bases vierges et sur une copie sans données personnelles. Arrêter les anciens traitements et éviter que deux versions écrivent en même temps. Prévoir `BOKEBI_PAUSED=1` durant la bascule. Le formulaire refuse alors les nouvelles demandes avec une page dédiée et le lien Signal est masqué. Les échanges existants doivent rester suivis.
2. Le démarrage web exécute `python manage.py migrate --noinput`, puis `python manage.py migrate --database=contacts --noinput`, puis `python manage.py collectstatic --noinput`. Vérifier les deux bases. Les anciennes tables de sondage restent hors de l’application. Les anciennes colonnes de rattachement sont conservées et nullables.
3. Depuis une console interactive privée, sans enregistrement de session, créer si nécessaire le compte de secours avec `python manage.py createsuperuser`. Pour **chaque** compte de gestion, y compris les comptes existants, exécuter `python manage.py enroll_totp IDENTIFIANT`. Saisir la clé dans une application TOTP, confirmer le code à six chiffres, puis effacer le contenu du terminal. Attendre le prochain code pour se connecter. Une réinscription réussie invalide les anciens appareils et leur accès à la file. En cas de perte, vérifier l’identité du titulaire avant de recommencer depuis la console sécurisée. Protéger la base principale et ses copies qui contiennent les secrets TOTP.
4. Utiliser des comptes individuels actifs avec statut équipe et uniquement les permissions `contacts.view_helprequestrecord` et `contacts.change_helprequestrecord` pour le suivi courant. Retirer les anciens droits. Ne jamais donner un compte de suivi à une personne qui participe seulement aux rencontres de quartier. Tester aussi le refus d’accès sans second facteur.

## 4. Alertes et maintenance

Configurer `BREVO_API_KEY`, `BREVO_SENDER_EMAIL` vérifié et `CONTACT_NOTIFICATION_RECIPIENTS` réservé au suivi. Préférer une boîte dédiée. Les alertes contiennent un lien vers la file sans référence au dossier. Les réponses aux personnes passent par une messagerie distincte. Désactiver les fonctions de suivi d’ouverture et de clic dans les services concernés.

Démarrer un service de maintenance à partir de `railway.maintenance.toml` après les migrations. Il exécute `python manage.py maintain_bokebi` toutes les cinq minutes et se termine. Vérifier les exécutions, les échecs et les alertes en attente avant d’activer `BOKEBI_DEFER_NOTIFICATIONS=1` sur le web pour éviter l’attente de Brevo à l’envoi. En l’absence de destinataire ou en cas d’échec, l’alerte redevient éligible après cinq minutes. Une panne de la maintenance retarde aussi les purges.

## 5. Recette et reprise

- En préproduction, désactiver la pause. Vérifier envoi avec et sans sélection, confirmation inaccessible depuis un autre navigateur, absence d’informations personnelles dans les alertes, panne d’envoi puis relance, changement de statut, revue à sept jours et purge à trente jours après clôture. Contrôler que les sessions expirées sont supprimées.
- Vérifier les anciens liens, la page de partage, le QR code et la copie manuelle sans JavaScript. Tester Signal si configuré. Tester le mode pause avec un formulaire déjà ouvert. Contrôler le contenu des journaux sans y déposer de vraies données.
- Une fois les contrôles validés, remettre `BOKEBI_PAUSED=0` sur le service publié. Suivre la file, l’ancienneté des demandes et le fonctionnement de la tâche. Aucun suivi de visiteur n’est nécessaire.
- En cas d’incident, suspendre les nouveaux envois. Avant toute nouvelle écriture, une restauration coordonnée reste possible. Après réception de demandes, privilégier une correction sur place. Un retour direct au schéma précédent imposerait des colonnes obligatoires à des demandes désormais sans sondage. Ne pas restaurer une sauvegarde par-dessus des demandes récentes ni réactiver les sondages. Réappliquer les effacements intervenus depuis une sauvegarde avant remise en ligne.
