=== SNTPT Formation Syndicale ===
Contributors: sntpt
Tags: formation, e-learning, syndicat, cours en ligne, quiz
Requires at least: 5.8
Tested up to: 6.6
Requires PHP: 7.4
Stable tag: 1.0.0
License: GPLv2 or later
License URI: https://www.gnu.org/licenses/gpl-2.0.html

Plateforme de formation en ligne pour les adhérents du SNTPT, inspirée du fonctionnement d'Udemy.

== Description ==

SNTPT Formation Syndicale transforme votre site WordPress en plateforme d'e-learning réservée aux
adhérents du syndicat. À la manière d'Udemy, chaque **formation** est composée de **leçons**
(vidéo, texte ou quiz) organisées dans un programme, avec suivi de progression et délivrance
d'un certificat de réussite une fois la formation complétée à 100 %.

**Fonctionnalités principales**

* Catalogue de formations avec recherche et filtre par catégorie
* Formations composées de leçons ordonnées : vidéo (YouTube, Vimeo ou fichier), texte, quiz
* Accès réservé aux adhérents à jour de cotisation (rôle « Adhérent SNTPT »)
* Inscription en un clic, suivi de progression par leçon et par formation
* Quiz de validation avec seuil de réussite configurable
* Certificat de réussite imprimable/téléchargeable en PDF via le navigateur
* Espace personnel « Mon espace » listant les formations suivies et leur progression
* Aperçus gratuits configurables par leçon
* Shortcodes simples à insérer dans n'importe quelle page

**Shortcodes**

* `[sntpt_catalogue]` — catalogue des formations
* `[sntpt_mon_espace]` — espace personnel de l'adhérent
* `[sntpt_formation id="123"]` — détail d'une formation
* `[sntpt_lecon id="123"]` — lecteur de leçon
* `[sntpt_certificat id="123"]` — certificat de réussite

== Installation ==

1. Copiez le dossier `sntpt-formation-syndicale` dans `/wp-content/plugins/`.
2. Activez le plugin depuis le menu **Extensions** de WordPress.
3. Rendez-vous dans **Formations SNTPT > Réglages** pour configurer le nom du syndicat, le
   seuil de réussite des quiz et le texte du certificat.
4. Créez vos catégories, formations et leçons depuis le menu **Formations SNTPT**.
5. Créez une page « Formations » avec le shortcode `[sntpt_catalogue]` et une page
   « Mon espace » avec le shortcode `[sntpt_mon_espace]`.
6. Depuis la fiche de chaque adhérent (Utilisateurs), renseignez son numéro d'adhérent et
   cochez « Cotisation à jour » pour lui donner accès aux formations.

== Frequently Asked Questions ==

= Comment restreindre l'accès aux seuls adhérents ? =

Chaque utilisateur doit avoir sa cotisation marquée « à jour » depuis son profil (accessible
aux administrateurs). Sans cela, l'inscription aux formations est refusée.

= Peut-on proposer un aperçu gratuit d'une formation ? =

Oui, cochez « Aperçu gratuit » sur une leçon pour la rendre accessible sans inscription.

= Les données sont-elles supprimées si je désinstalle le plugin ? =

Non, sauf si vous cochez explicitement « Supprimer toutes les données » dans les réglages
avant de désinstaller le plugin.

== Changelog ==

= 1.0.0 =
* Version initiale : formations, leçons, quiz, inscriptions, progression, certificats.
