<?php
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}
?>
<div class="wrap sntpt-admin">
	<h1><?php esc_html_e( 'Réglages — Formation Syndicale SNTPT', 'sntpt-formation' ); ?></h1>
	<form method="post" action="options.php">
		<?php settings_fields( 'sntpt_formation_options_group' ); ?>
		<table class="form-table">
			<tr>
				<th><label for="sntpt_nom_syndicat"><?php esc_html_e( 'Nom du syndicat', 'sntpt-formation' ); ?></label></th>
				<td><input type="text" id="sntpt_nom_syndicat" name="sntpt_formation_options[nom_syndicat]" value="<?php echo esc_attr( $options['nom_syndicat'] ?? 'SNTPT' ); ?>" class="regular-text"></td>
			</tr>
			<tr>
				<th><label for="sntpt_seuil"><?php esc_html_e( 'Seuil de réussite des quiz (%)', 'sntpt-formation' ); ?></label></th>
				<td><input type="number" min="0" max="100" id="sntpt_seuil" name="sntpt_formation_options[seuil_reussite_quiz]" value="<?php echo esc_attr( $options['seuil_reussite_quiz'] ?? 70 ); ?>"></td>
			</tr>
			<tr>
				<th><label for="sntpt_couleur"><?php esc_html_e( 'Couleur principale', 'sntpt-formation' ); ?></label></th>
				<td><input type="text" id="sntpt_couleur" name="sntpt_formation_options[couleur_principale]" value="<?php echo esc_attr( $options['couleur_principale'] ?? '#5b2a86' ); ?>" class="regular-text" placeholder="#5b2a86"></td>
			</tr>
			<tr>
				<th><label for="sntpt_texte_certificat"><?php esc_html_e( 'Texte du certificat', 'sntpt-formation' ); ?></label></th>
				<td>
					<textarea id="sntpt_texte_certificat" name="sntpt_formation_options[texte_certificat]" rows="4" class="large-text"><?php echo esc_textarea( $options['texte_certificat'] ?? '' ); ?></textarea>
					<p class="description"><?php esc_html_e( 'Utilisez {nom_adherent} et {titre_formation} comme variables.', 'sntpt-formation' ); ?></p>
				</td>
			</tr>
			<tr>
				<th><?php esc_html_e( 'Suppression des données', 'sntpt-formation' ); ?></th>
				<td>
					<label>
						<input type="checkbox" name="sntpt_formation_options[supprimer_donnees]" value="1" <?php checked( ( $options['supprimer_donnees'] ?? 'non' ), 'oui' ); ?>>
						<?php esc_html_e( 'Supprimer toutes les données du plugin (formations, inscriptions, progression) lors de la désinstallation', 'sntpt-formation' ); ?>
					</label>
				</td>
			</tr>
		</table>
		<?php submit_button(); ?>
	</form>
</div>
