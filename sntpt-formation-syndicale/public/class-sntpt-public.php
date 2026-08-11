<?php
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Gère les assets et le rendu front-end du plugin (protection de contenu incluse).
 */
class SNTPT_Public {

	public static function init() {
		add_action( 'wp_enqueue_scripts', array( __CLASS__, 'enqueue_assets' ) );
		add_filter( 'the_content', array( __CLASS__, 'injecter_contenu_formation' ) );
		add_filter( 'the_content', array( __CLASS__, 'injecter_contenu_lecon' ) );

		// Empêche la fuite du contenu protégé via l'API REST.
		add_filter( 'rest_prepare_sntpt_lecon', array( __CLASS__, 'proteger_rest_lecon' ), 10, 3 );
	}

	public static function enqueue_assets() {
		wp_enqueue_style( 'sntpt-public', SNTPT_FORMATION_URL . 'public/css/public.css', array(), SNTPT_FORMATION_VERSION );
		wp_enqueue_script( 'sntpt-public', SNTPT_FORMATION_URL . 'public/js/public.js', array( 'jquery' ), SNTPT_FORMATION_VERSION, true );

		wp_localize_script(
			'sntpt-public',
			'sntptFormation',
			array(
				'ajaxUrl' => admin_url( 'admin-ajax.php' ),
				'nonce'   => wp_create_nonce( 'sntpt_frontend_nonce' ),
				'i18n'    => array(
					'confirmation_inscription' => __( 'Confirmer votre inscription à cette formation ?', 'sntpt-formation' ),
					'erreur_generique'         => __( 'Une erreur est survenue. Veuillez réessayer.', 'sntpt-formation' ),
				),
			)
		);
	}

	/**
	 * Sur la page d'une formation (CPT sntpt_formation), affiche automatiquement
	 * le programme et le bouton d'inscription à la suite du contenu.
	 */
	public static function injecter_contenu_formation( $content ) {
		if ( ! is_singular( 'sntpt_formation' ) || ! in_the_loop() || ! is_main_query() ) {
			return $content;
		}
		return $content . do_shortcode( '[sntpt_formation id="' . get_the_ID() . '"]' );
	}

	/**
	 * Sur la page d'une leçon (CPT sntpt_lecon), affiche le lecteur de leçon protégé.
	 */
	public static function injecter_contenu_lecon( $content ) {
		if ( ! is_singular( 'sntpt_lecon' ) || ! in_the_loop() || ! is_main_query() ) {
			return $content;
		}
		return do_shortcode( '[sntpt_lecon id="' . get_the_ID() . '"]' );
	}

	/**
	 * Empêche la récupération du contenu d'une leçon via l'API REST par un utilisateur
	 * non inscrit à la formation correspondante (sauf aperçu gratuit).
	 */
	public static function proteger_rest_lecon( $response, $post, $request ) {
		$gratuit = get_post_meta( $post->ID, '_sntpt_gratuit', true );
		if ( '1' === $gratuit ) {
			return $response;
		}

		$user_id = get_current_user_id();
		$formation_id = absint( get_post_meta( $post->ID, '_sntpt_formation_id', true ) );

		$autorise = $user_id && ( SNTPT_Helpers::est_inscrit( $user_id, $formation_id ) || current_user_can( 'gerer_formations' ) );

		if ( ! $autorise ) {
			$data = $response->get_data();
			if ( isset( $data['content']['rendered'] ) ) {
				$data['content']['rendered'] = '';
			}
			$response->set_data( $data );
		}

		return $response;
	}
}
