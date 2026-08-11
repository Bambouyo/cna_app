<?php
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Gère l'affichage et la notation des quiz de fin de leçon.
 */
class SNTPT_Quiz {

	public static function init() {
		add_action( 'wp_ajax_sntpt_soumettre_quiz', array( __CLASS__, 'ajax_soumettre_quiz' ) );
	}

	/**
	 * Retourne les questions d'un quiz sans révéler la bonne réponse (pour l'affichage front).
	 */
	public static function get_questions_publiques( $quiz_id ) {
		$questions = get_post_meta( $quiz_id, '_sntpt_questions', true );
		if ( ! is_array( $questions ) ) {
			return array();
		}

		$publiques = array();
		foreach ( $questions as $index => $q ) {
			$publiques[] = array(
				'index'    => $index,
				'question' => $q['question'],
				'options'  => $q['options'],
			);
		}
		return $publiques;
	}

	public static function ajax_soumettre_quiz() {
		check_ajax_referer( 'sntpt_frontend_nonce', 'nonce' );

		if ( ! is_user_logged_in() ) {
			wp_send_json_error( array( 'message' => __( 'Vous devez être connecté.', 'sntpt-formation' ) ) );
		}

		$quiz_id  = isset( $_POST['quiz_id'] ) ? absint( $_POST['quiz_id'] ) : 0;
		$lecon_id = isset( $_POST['lecon_id'] ) ? absint( $_POST['lecon_id'] ) : 0;
		$reponses = isset( $_POST['reponses'] ) && is_array( $_POST['reponses'] ) ? array_map( 'absint', wp_unslash( $_POST['reponses'] ) ) : array();

		if ( ! $quiz_id || 'sntpt_quiz' !== get_post_type( $quiz_id ) ) {
			wp_send_json_error( array( 'message' => __( 'Quiz introuvable.', 'sntpt-formation' ) ) );
		}

		$formation_id = absint( get_post_meta( $lecon_id, '_sntpt_formation_id', true ) );
		$user_id      = get_current_user_id();

		if ( ! SNTPT_Helpers::est_inscrit( $user_id, $formation_id ) ) {
			wp_send_json_error( array( 'message' => __( 'Vous devez être inscrit à cette formation.', 'sntpt-formation' ) ) );
		}

		$questions = get_post_meta( $quiz_id, '_sntpt_questions', true );
		if ( ! is_array( $questions ) || empty( $questions ) ) {
			wp_send_json_error( array( 'message' => __( 'Ce quiz ne contient aucune question.', 'sntpt-formation' ) ) );
		}

		$total   = count( $questions );
		$correct = 0;
		foreach ( $questions as $index => $q ) {
			if ( isset( $reponses[ $index ] ) && (int) $reponses[ $index ] === (int) $q['correct'] ) {
				$correct++;
			}
		}
		$score = $total > 0 ? round( ( $correct / $total ) * 100 ) : 0;
		$seuil = (int) SNTPT_Helpers::get_option( 'seuil_reussite_quiz', 70 );
		$reussi = $score >= $seuil;

		global $wpdb;
		$table = $wpdb->prefix . 'sntpt_quiz_resultats';
		$wpdb->insert(
			$table,
			array(
				'user_id'      => $user_id,
				'quiz_id'      => $quiz_id,
				'lecon_id'     => $lecon_id,
				'score'        => $score,
				'reussi'       => $reussi ? 1 : 0,
				'reponses'     => wp_json_encode( $reponses ),
				'date_passage' => current_time( 'mysql' ),
			),
			array( '%d', '%d', '%d', '%d', '%d', '%s', '%s' )
		);

		$progression_complete = false;
		if ( $reussi && $lecon_id ) {
			$resultat = SNTPT_Progression::marquer_termine( $user_id, $lecon_id );
			$progression_complete = ! is_wp_error( $resultat );
		}

		wp_send_json_success(
			array(
				'score'   => $score,
				'seuil'   => $seuil,
				'reussi'  => $reussi,
				'total'   => $total,
				'correct' => $correct,
				'lecon_validee' => $progression_complete,
				'pourcentage' => $formation_id ? SNTPT_Helpers::pourcentage_progression( $user_id, $formation_id ) : 0,
			)
		);
	}
}
