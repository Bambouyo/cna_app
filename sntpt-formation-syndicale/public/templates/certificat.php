<?php
/**
 * Template : certificat de réussite (imprimable en PDF via le navigateur).
 *
 * Variables disponibles : $user, $formation_titre, $nom_syndicat, $texte, $numero, $formation_id.
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}
?>
<div class="sntpt-certificat">
	<div class="sntpt-certificat__cadre">
		<p class="sntpt-certificat__syndicat"><?php echo esc_html( $nom_syndicat ); ?></p>
		<h2 class="sntpt-certificat__titre"><?php esc_html_e( 'Certificat de réussite', 'sntpt-formation' ); ?></h2>
		<p class="sntpt-certificat__texte"><?php echo esc_html( $texte ); ?></p>
		<p class="sntpt-certificat__date">
			<?php
			printf(
				/* translators: %s: date d'obtention */
				esc_html__( 'Délivré le %s', 'sntpt-formation' ),
				esc_html( date_i18n( get_option( 'date_format' ) ) )
			);
			?>
		</p>
		<p class="sntpt-certificat__numero"><?php esc_html_e( 'N° de certificat :', 'sntpt-formation' ); ?> <?php echo esc_html( $numero ); ?></p>
	</div>
	<button class="sntpt-btn sntpt-btn--principal sntpt-certificat__imprimer" onclick="window.print()"><?php esc_html_e( 'Imprimer / Télécharger en PDF', 'sntpt-formation' ); ?></button>
</div>
