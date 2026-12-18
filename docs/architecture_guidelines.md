# Architecture de Bokebi

## Responsabilités

Le cœur `domain/` contient le modèle métier, les transitions, les cas d’usage et les interfaces de stockage et d’horloge. Il dépend uniquement de la bibliothèque standard. Django valide et présente les entrées, gère les sessions et adapte les deux bases. Le nom historique `surveys` reste celui de l’application web pour préserver les migrations.

## De la demande à la réponse

1. Le formulaire crée un identifiant aléatoire signé avec une clé propre à la session. Chaque onglet peut avoir son propre formulaire. La validité maximale est d’une heure. La protection CSRF reste active.
2. Le serveur valide l’e-mail, refuse les catégories inconnues et déduplique les choix. La clé primaire de la demande garantit que deux envois du même formulaire ne créent qu’un dossier. Le premier envoi valide prévaut. Deux formulaires distincts peuvent utiliser la même adresse.
3. La base `contacts` reçoit l’identifiant, l’adresse, les codes choisis, le statut, les dates de suivi et l’échéance de notification. La base `default` contient comptes, appareils TOTP et sessions. Aucune relation entre bases. La session publique ne contient ni adresse ni réponses.
4. Le reçu de confirmation signé est aléatoire, indépendant du dossier et lié à la session. Il ne permet aucune lecture de données. Le site interdit la mise en cache des pages privées et l’envoi de l’adresse de confirmation comme référent.
5. Une échéance persistée permet de reprendre les alertes en cas d’échec. Par défaut, une première tentative suit la validation de la transaction. En mode différé, seule la tâche de maintenance traite les alertes. Le verrou sur la ligne sérialise les tentatives et les transitions. Une réponse incertaine du prestataire peut produire deux alertes génériques pour le même dossier.
6. La file affiche les demandes les plus anciennes en premier. Une demande nouvelle est signalée après sept jours. Cette indication est interne. Les actions autorisées passent de « Nouveau » à « Contacté », puis à « En cours ». La clôture est possible à tout moment. Sortir de « Nouveau » arrête les alertes. La maintenance supprime les dossiers clos depuis au moins trente jours et les sessions expirées.

## Partage et anciennes données

Les actions de copie et de partage utilisent l’accueil défini par `BOKEBI_PUBLIC_URL`, indépendamment des paramètres de la page visitée. L’adresse s’ajoute lors de la copie. Le QR code imprimable pointe vers `https://www.bokebi.fr/`. Il n’existe ni groupe par entreprise, ni résultat, ni code de rattachement. Le navigateur propose la copie ou le partage natif uniquement sur action explicite. Le texte reste sélectionnable sans JavaScript. Le QR code est statique. Si le domaine change, le régénérer et décoder l’image rendue avant toute impression.

Dans une petite équipe, trois ou cinq réponses ne garantissent pas l’anonymat. Une comparaison de résultats successifs, un motif rare, un lien transmis à la direction ou la connaissance des horaires peuvent suffire. Le nouveau parcours fonctionne dès la première demande. La discussion entre collègues passe par une démarche volontaire et des accords individuels.

Les anciennes routes renvoient le même contenu HTTP 410 sans interroger les tables de sondage. Les migrations `surveys/0003` et `contacts/0005` retirent ces données de l’ORM en conservant les tables et les valeurs existantes. Les deux anciennes colonnes de rattachement restent nulles pour les nouvelles demandes. Les dossiers historiques encore dans la file suivent les mêmes règles de purge que les autres. Une opération distincte doit traiter les archives restantes. Avant toute future reconstruction de table, vérifier le sort des colonnes hors ORM, en particulier sous SQLite.

## Vérification

Les tests isolent le domaine, la validation HTTP, les deux bases et les droits. Les essais de migration partent aussi des schémas précédents. PostgreSQL vérifie les envois concurrents. Chromium vérifie la navigation clavier, le téléphone sans JavaScript, l’isolement de la confirmation et le premier écran en portrait et paysage de 320 à 1 920 px de large. La hauteur du premier écran tient compte des barres du navigateur. Le texte agrandi peut allonger la page sans bloquer le défilement. La CI exige 100 % de couverture des lignes et branches du code applicatif Python et JavaScript.
