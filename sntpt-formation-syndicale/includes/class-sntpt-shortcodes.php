<?php
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Déclare les shortcodes front-end du plugin.
 */
class SNTPT_Shortcodes {

	public static function init() {
		add_shortcode( 'sntpt_catalogue', array( __CLASS__, 'shortcode_catalogue' ) );
		add_shortcode( 'sntpt_formation', array( __CLASS__, 'shortcode_formation' ) );
		add_shortcode( 'sntpt_lecon', array( __CLASS__, 'shortcode_lecon' ) );
		add_shortcode( 'sntpt_mon_espace', array( __CLASS__, 'shortcode_mon_espace' ) );
		add_shortcode( 'sntpt_certificat', array( __CLASS__, 'shortcode_certificat' ) );
	}

	public static function shortcode_catalogue( $atts ) {
		$atts = shortcode_atts(
			array(
				'categorie' => '',
				'nombre'    => 12,
			),
			$atts,
			'sntpt_catalogue'
		);

		$args = array(
			'post_type'      => 'sntpt_formation',
			'post_status'    => 'publish',
			'posts_per_page' => absint( $atts['nombre'] ),
		);

		if ( ! empty( $atts['categorie'] ) ) {
			$args['tax_query'] = array(
				array(
					'taxonomy' => 'sntpt_categorie',
					'field'    => 'slug',
					'terms'    => sanitize_title( $atts['categorie'] ),
				),
			);
		}

		if ( isset( $_GET['sntpt_recherche'] ) && '' !== trim( wp_unslash( $_GET['sntpt_recherche'] ) ) ) {
			$args['s'] = sanitize_text_field( wp_unslash( $_GET['sntpt_recherche'] ) );
		}
		if ( isset( $_GET['sntpt_cat'] ) && '' !== $_GET['sntpt_cat'] ) {
			$args['tax_query'] = array(
				array(
					'taxonomy' => 'sntpt_categorie',
					'field'    => 'slug',
					'terms'    => sanitize_title( wp_unslash( $_GET['sntpt_cat'] ) ),
				),
			);
		}

		$formations = new WP_Query( $args );
		$categories = get_terms( array( 'taxonomy' => 'sntpt_categorie', 'hide_empty' => false ) );

		ob_start();
		include SNTPT_FORMATION_DIR . 'public/templates/catalogue.php';
		return ob_get_clean();
	}

	public static function shortcode_formation( $atts ) {
		$atts = shortcode_atts( array( 'id' => get_the_ID() ), $atts, 'sntpt_formation' );
		$formation_id = absint( $atts['id'] );

		if ( ! $formation_id || 'sntpt_formation' !== get_post_type( $formation_id ) ) {
			return '<p>' . esc_html__( 'Formation introuvable.', 'sntpt-formation' ) . '</p>';
		}

		ob_start();
		include SNTPT_FORMATION_DIR . 'public/templates/single-formation.php';
		return ob_get_clean();
	}

	public static function shortcode_lecon( $atts ) {
		$atts = shortcode_atts( array( 'id' => get_the_ID() ), $atts, 'sntpt_lecon' );
		$lecon_id = absint( $atts['id'] );

		if ( ! $lecon_id || 'sntpt_lecon' !== get_post_type( $lecon_id ) ) {
			return '<p>' . esc_html__( 'Leçon introuvable.', 'sntpt-formation' ) . '</p>';
		}

		ob_start();
		include SNTPT_FORMATION_DIR . 'public/templates/lecon.php';
		return ob_get_clean();
	}

	public static function shortcode_mon_espace() {
		ob_start();
		include SNTPT_FORMATION_DIR . 'public/templates/mon-espace.php';
		return ob_get_clean();
	}

	public static function shortcode_certificat( $atts ) {
		$atts = shortcode_atts( array( 'id' => 0 ), $atts, 'sntpt_certificat' );
		$formation_id = absint( $atts['id'] );
		if ( ! $formation_id ) {
			return '<p>' . esc_html__( 'Formation non spécifiée.', 'sntpt-formation' ) . '</p>';
		}
		return SNTPT_Certificat::render( $formation_id );
	}
}
