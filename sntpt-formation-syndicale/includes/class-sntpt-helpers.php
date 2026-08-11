<?php
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Fonctions utilitaires partagées entre les modules du plugin.
 */
class SNTPT_Helpers {

	public static function get_option( $key, $default = '' ) {
		$options = get_option( 'sntpt_formation_options', array() );
		return isset( $options[ $key ] ) ? $options[ $key ] : $default;
	}

	/**
	 * Retourne la liste ordonnée des leçons d'une formation.
	 */
	public static function get_lecons_formation( $formation_id ) {
		return get_posts(
			array(
				'post_type'      => 'sntpt_lecon',
				'posts_per_page' => -1,
				'post_status'    => 'publish',
				'meta_query'     => array(
					'relation'      => 'AND',
					'formation_clause' => array(
						'key'     => '_sntpt_formation_id',
						'value'   => $formation_id,
						'compare' => '=',
						'type'    => 'NUMERIC',
					),
					'ordre_clause'  => array(
						'key'     => '_sntpt_ordre',
						'compare' => 'EXISTS',
						'type'    => 'NUMERIC',
					),
				),
				'orderby'        => array( 'ordre_clause' => 'ASC' ),
			)
		);
	}

	public static function get_quiz_by_lecon( $lecon_id ) {
		$quiz = get_posts(
			array(
				'post_type'      => 'sntpt_quiz',
				'posts_per_page' => 1,
				'meta_key'       => '_sntpt_lecon_id',
				'meta_value'     => $lecon_id,
			)
		);
		return ! empty( $quiz ) ? $quiz[0] : null;
	}

	public static function est_inscrit( $user_id, $formation_id ) {
		global $wpdb;
		$table = $wpdb->prefix . 'sntpt_inscriptions';
		$row   = $wpdb->get_row(
			$wpdb->prepare(
				"SELECT * FROM {$table} WHERE user_id = %d AND formation_id = %d",
				$user_id,
				$formation_id
			)
		);
		return $row;
	}

	public static function lecon_terminee( $user_id, $lecon_id ) {
		global $wpdb;
		$table = $wpdb->prefix . 'sntpt_progression';
		$count = $wpdb->get_var(
			$wpdb->prepare(
				"SELECT COUNT(*) FROM {$table} WHERE user_id = %d AND lecon_id = %d",
				$user_id,
				$lecon_id
			)
		);
		return $count > 0;
	}

	/**
	 * Calcule le pourcentage de progression d'un adhérent dans une formation.
	 */
	public static function pourcentage_progression( $user_id, $formation_id ) {
		$lecons = self::get_lecons_formation( $formation_id );
		if ( empty( $lecons ) ) {
			return 0;
		}

		global $wpdb;
		$table = $wpdb->prefix . 'sntpt_progression';
		$termine = (int) $wpdb->get_var(
			$wpdb->prepare(
				"SELECT COUNT(*) FROM {$table} WHERE user_id = %d AND formation_id = %d",
				$user_id,
				$formation_id
			)
		);

		$total = count( $lecons );
		return $total > 0 ? min( 100, round( ( $termine / $total ) * 100 ) ) : 0;
	}

	public static function formation_completee( $user_id, $formation_id ) {
		return 100 === self::pourcentage_progression( $user_id, $formation_id );
	}

	/**
	 * Génère une URL vidéo intégrable (embed) à partir d'une URL YouTube/Vimeo classique.
	 */
	public static function get_embed_url( $url ) {
		if ( empty( $url ) ) {
			return '';
		}

		if ( preg_match( '/youtu\.be\/([a-zA-Z0-9_-]+)/', $url, $m ) || preg_match( '/youtube\.com.*[?&]v=([a-zA-Z0-9_-]+)/', $url, $m ) ) {
			return 'https://www.youtube.com/embed/' . $m[1];
		}

		if ( preg_match( '/vimeo\.com\/(\d+)/', $url, $m ) ) {
			return 'https://player.vimeo.com/video/' . $m[1];
		}

		return $url;
	}

	public static function est_video_fichier( $url ) {
		return (bool) preg_match( '/\.(mp4|webm|ogg)$/i', $url );
	}

	public static function genere_numero_certificat( $user_id, $formation_id ) {
		return strtoupper( 'SNTPT-' . $formation_id . '-' . $user_id . '-' . substr( md5( $user_id . '-' . $formation_id . '-' . wp_salt( 'nonce' ) ), 0, 6 ) );
	}
}
