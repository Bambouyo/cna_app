<?php
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}
?>
<div class="wrap sntpt-admin">
	<h1><?php esc_html_e( 'Aide & Shortcodes', 'sntpt-formation' ); ?></h1>

	<h2><?php esc_html_e( 'Mise en route', 'sntpt-formation' ); ?></h2>
	<ol>
		<li><?php esc_html_e( 'Créez vos catégories de formation dans le menu « Catégories ».', 'sntpt-formation' ); ?></li>
		<li><?php esc_html_e( 'Créez une formation (titre, description, image mise en avant, formateur, niveau, objectifs).', 'sntpt-formation' ); ?></li>
		<li><?php esc_html_e( 'Depuis la formation, ajoutez ses leçons (vidéo, texte ou quiz) et définissez leur ordre.', 'sntpt-formation' ); ?></li>
		<li><?php esc_html_e( 'Créez une page « Formations » et insérez-y le shortcode [sntpt_catalogue].', 'sntpt-formation' ); ?></li>
		<li><?php esc_html_e( 'Créez une page « Mon espace » et insérez-y le shortcode [sntpt_mon_espace].', 'sntpt-formation' ); ?></li>
		<li><?php esc_html_e( 'Renseignez le numéro d\'adhérent et le statut de cotisation depuis le profil de chaque utilisateur pour autoriser l\'accès aux formations.', 'sntpt-formation' ); ?></li>
	</ol>

	<h2><?php esc_html_e( 'Shortcodes disponibles', 'sntpt-formation' ); ?></h2>
	<table class="widefat striped">
		<thead>
			<tr>
				<th><?php esc_html_e( 'Shortcode', 'sntpt-formation' ); ?></th>
				<th><?php esc_html_e( 'Description', 'sntpt-formation' ); ?></th>
			</tr>
		</thead>
		<tbody>
			<tr>
				<td><code>[sntpt_catalogue]</code></td>
				<td><?php esc_html_e( 'Affiche le catalogue des formations, avec recherche et filtre par catégorie. Attributs optionnels : categorie, nombre.', 'sntpt-formation' ); ?></td>
			</tr>
			<tr>
				<td><code>[sntpt_mon_espace]</code></td>
				<td><?php esc_html_e( 'Affiche l\'espace personnel de l\'adhérent connecté : formations suivies et progression.', 'sntpt-formation' ); ?></td>
			</tr>
			<tr>
				<td><code>[sntpt_formation id="123"]</code></td>
				<td><?php esc_html_e( 'Affiche le détail d\'une formation (déjà inséré automatiquement sur la page de la formation).', 'sntpt-formation' ); ?></td>
			</tr>
			<tr>
				<td><code>[sntpt_lecon id="123"]</code></td>
				<td><?php esc_html_e( 'Affiche le lecteur d\'une leçon (déjà inséré automatiquement sur la page de la leçon).', 'sntpt-formation' ); ?></td>
			</tr>
			<tr>
				<td><code>[sntpt_certificat id="123"]</code></td>
				<td><?php esc_html_e( 'Affiche le certificat de réussite pour la formation dont l\'ID est indiqué, si l\'adhérent l\'a complétée à 100%.', 'sntpt-formation' ); ?></td>
			</tr>
		</tbody>
	</table>
</div>
