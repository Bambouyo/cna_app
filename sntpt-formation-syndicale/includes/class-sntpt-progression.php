<?php
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Gère le suivi de progression des adhérents dans les leçons d'une formation.
 */
class SNTPT_Progression {

	public static function init() {
		add_action( 'wp_ajax_sntpt_marquer_termine', array( __CLASS__, 'ajax_marquer_termine' ) );
	}

	public static function marquer_termine( $user_id, $lecon_id ) {
		$formation_id = absint( get_post_meta( $lecon_id, '_sntpt_formation_id', true ) );
		if ( ! $formation_id ) {
			return new WP_Error( 'donnees_invalides', __( 'Leçon invalide.', 'sntpt-formation' ) );
		}

		if ( ! SNTPT_Helpers::est_inscrit( $user_id, $formation_id ) ) {
			return new WP_Error( 'non_inscrit', __( 'Vous devez être inscrit à cette formation.', 'sntpt-formation' ) );
		}

		if ( SNTPT_Helpers::lecon_terminee( $user_id, $lecon_id ) ) {
			return true;
		}

		global $wpdb;
		$table = $wpdb->prefix . 'sntpt_progression';
		$inserted = $wpdb->insert(
			$table,
			array(
				'user_id'         => $user_id,
				'formation_id'    => $formation_id,
				'lecon_id'        => $lecon_id,
				'statut'          => 'termine',
				'date_completion' => current_time( 'mysql' ),
			),
			array( '%d', '%d', '%d', '%s', '%s' )
		);

		if ( false === $inserted ) {
			return new WP_Error( 'erreur_bdd', __( 'Erreur lors de l\'enregistrement de la progression.', 'sntpt-formation' ) );
		}

		// Si la formation est désormais complétée à 100%, on enregistre la date de complétion.
		if ( SNTPT_Helpers::formation_completee( $user_id, $formation_id ) ) {
			$table_inscriptions = $wpdb->prefix . 'sntpt_inscriptions';
			$wpdb->update(
				$table_inscriptions,
				array(
					'statut'          => 'complete',
					'date_completion' => current_time( 'mysql' ),
				),
				array(
					'user_id'      => $user_id,
					'formation_id' => $formation_id,
				),
				array( '%s', '%s' ),
				array( '%d', '%d' )
			);
		}

		return true;
	}

	public static function ajax_marquer_termine() {
		check_ajax_referer( 'sntpt_frontend_nonce', 'nonce' );

		if ( ! is_user_logged_in() ) {
			wp_send_json_error( array( 'message' => __( 'Vous devez être connecté.', 'sntpt-formation' ) ) );
		}

		$lecon_id = isset( $_POST['lecon_id'] ) ? absint( $_POST['lecon_id'] ) : 0;
		if ( ! $lecon_id || 'sntpt_lecon' !== get_post_type( $lecon_id ) ) {
			wp_send_json_error( array( 'message' => __( 'Leçon introuvable.', 'sntpt-formation' ) ) );
		}

		// Les leçons de type "quiz" doivent être validées via le quiz, pas manuellement.
		if ( 'quiz' === get_post_meta( $lecon_id, '_sntpt_type', true ) ) {
			wp_send_json_error( array( 'message' => __( 'Veuillez valider le quiz pour terminer cette leçon.', 'sntpt-formation' ) ) );
		}

		$user_id = get_current_user_id();
		$result  = self::marquer_termine( $user_id, $lecon_id );

		if ( is_wp_error( $result ) ) {
			wp_send_json_error( array( 'message' => $result->get_error_message() ) );
		}

		$formation_id = absint( get_post_meta( $lecon_id, '_sntpt_formation_id', true ) );
		wp_send_json_success(
			array(
				'message'    => __( 'Leçon marquée comme terminée.', 'sntpt-formation' ),
				'pourcentage' => SNTPT_Helpers::pourcentage_progression( $user_id, $formation_id ),
				'complete'   => SNTPT_Helpers::formation_completee( $user_id, $formation_id ),
			)
		);
	}
}
