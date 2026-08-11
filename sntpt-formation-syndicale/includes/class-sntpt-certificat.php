<?php
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Gère la génération des certificats de réussite (HTML imprimable en PDF via le navigateur).
 */
class SNTPT_Certificat {

	public static function init() {
		// Rien à accrocher pour l'instant : rendu géré via shortcode (voir SNTPT_Shortcodes).
	}

	public static function peut_obtenir_certificat( $user_id, $formation_id ) {
		return SNTPT_Helpers::est_inscrit( $user_id, $formation_id ) && SNTPT_Helpers::formation_completee( $user_id, $formation_id );
	}

	public static function render( $formation_id ) {
		if ( ! is_user_logged_in() ) {
			return '<p>' . esc_html__( 'Veuillez vous connecter pour accéder à votre certificat.', 'sntpt-formation' ) . '</p>';
		}

		$user_id = get_current_user_id();

		if ( ! self::peut_obtenir_certificat( $user_id, $formation_id ) ) {
			return '<p>' . esc_html__( 'Ce certificat n\'est pas encore disponible : terminez toutes les leçons de la formation pour le débloquer.', 'sntpt-formation' ) . '</p>';
		}

		$user           = get_userdata( $user_id );
		$formation_titre = get_the_title( $formation_id );
		$nom_syndicat   = SNTPT_Helpers::get_option( 'nom_syndicat', 'SNTPT' );
		$texte          = SNTPT_Helpers::get_option( 'texte_certificat', '' );
		$numero         = SNTPT_Helpers::genere_numero_certificat( $user_id, $formation_id );

		$texte = str_replace(
			array( '{nom_adherent}', '{titre_formation}' ),
			array( $user->display_name, $formation_titre ),
			$texte
		);

		ob_start();
		include SNTPT_FORMATION_DIR . 'public/templates/certificat.php';
		return ob_get_clean();
	}
}
