<?php
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Gère l'inscription des adhérents aux formations.
 */
class SNTPT_Inscription {

	public static function init() {
		add_action( 'wp_ajax_sntpt_inscription', array( __CLASS__, 'ajax_inscription' ) );
	}

	/**
	 * Inscrit un utilisateur à une formation (appelé en interne ou via AJAX).
	 *
	 * @return true|WP_Error
	 */
	public static function inscrire( $user_id, $formation_id ) {
		if ( ! $user_id || ! $formation_id || 'sntpt_formation' !== get_post_type( $formation_id ) ) {
			return new WP_Error( 'donnees_invalides', __( 'Données invalides.', 'sntpt-formation' ) );
		}

		if ( ! SNTPT_Adherent::is_adherent_actif( $user_id ) ) {
			return new WP_Error( 'acces_refuse', __( 'Votre cotisation doit être à jour pour vous inscrire à une formation. Contactez votre section syndicale.', 'sntpt-formation' ) );
		}

		if ( SNTPT_Helpers::est_inscrit( $user_id, $formation_id ) ) {
			return true;
		}

		global $wpdb;
		$table = $wpdb->prefix . 'sntpt_inscriptions';
		$inserted = $wpdb->insert(
			$table,
			array(
				'user_id'          => $user_id,
				'formation_id'     => $formation_id,
				'statut'           => 'active',
				'date_inscription' => current_time( 'mysql' ),
			),
			array( '%d', '%d', '%s', '%s' )
		);

		if ( false === $inserted ) {
			return new WP_Error( 'erreur_bdd', __( 'Une erreur est survenue lors de l\'inscription.', 'sntpt-formation' ) );
		}

		return true;
	}

	public static function ajax_inscription() {
		check_ajax_referer( 'sntpt_frontend_nonce', 'nonce' );

		if ( ! is_user_logged_in() ) {
			wp_send_json_error( array( 'message' => __( 'Vous devez être connecté pour vous inscrire.', 'sntpt-formation' ) ) );
		}

		$formation_id = isset( $_POST['formation_id'] ) ? absint( $_POST['formation_id'] ) : 0;
		$result = self::inscrire( get_current_user_id(), $formation_id );

		if ( is_wp_error( $result ) ) {
			wp_send_json_error( array( 'message' => $result->get_error_message() ) );
		}

		wp_send_json_success( array( 'message' => __( 'Inscription réussie !', 'sntpt-formation' ) ) );
	}

	/**
	 * Retourne la liste des formations auxquelles un utilisateur est inscrit.
	 */
	public static function get_formations_utilisateur( $user_id ) {
		global $wpdb;
		$table = $wpdb->prefix . 'sntpt_inscriptions';
		$ids = $wpdb->get_col(
			$wpdb->prepare(
				"SELECT formation_id FROM {$table} WHERE user_id = %d ORDER BY date_inscription DESC",
				$user_id
			)
		);

		if ( empty( $ids ) ) {
			return array();
		}

		return get_posts(
			array(
				'post_type'      => 'sntpt_formation',
				'post__in'       => $ids,
				'orderby'        => 'post__in',
				'posts_per_page' => -1,
			)
		);
	}
}
