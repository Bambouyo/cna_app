<?php
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Gère la création des tables personnalisées, du rôle "adhérent" et des options
 * par défaut lors de l'activation du plugin.
 */
class SNTPT_Activator {

	public static function activate() {
		self::create_tables();
		self::create_roles();
		self::create_default_options();

		// S'assurer que les CPT sont enregistrés avant de flusher les permaliens.
		require_once SNTPT_FORMATION_DIR . 'includes/class-sntpt-cpt.php';
		SNTPT_CPT::register_post_types();
		SNTPT_CPT::register_taxonomies();

		update_option( 'sntpt_formation_db_version', SNTPT_FORMATION_DB_VERSION );

		flush_rewrite_rules();
	}

	/**
	 * Crée les tables personnalisées nécessaires au suivi des inscriptions,
	 * de la progression et des résultats de quiz.
	 */
	public static function create_tables() {
		global $wpdb;

		$charset_collate = $wpdb->get_charset_collate();

		require_once ABSPATH . 'wp-admin/includes/upgrade.php';

		$table_inscriptions = $wpdb->prefix . 'sntpt_inscriptions';
		$sql_inscriptions   = "CREATE TABLE {$table_inscriptions} (
			id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
			user_id BIGINT UNSIGNED NOT NULL,
			formation_id BIGINT UNSIGNED NOT NULL,
			statut VARCHAR(20) NOT NULL DEFAULT 'active',
			date_inscription DATETIME NOT NULL,
			date_completion DATETIME NULL,
			PRIMARY KEY  (id),
			UNIQUE KEY user_formation (user_id, formation_id),
			KEY formation_id (formation_id)
		) {$charset_collate};";
		dbDelta( $sql_inscriptions );

		$table_progression = $wpdb->prefix . 'sntpt_progression';
		$sql_progression   = "CREATE TABLE {$table_progression} (
			id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
			user_id BIGINT UNSIGNED NOT NULL,
			formation_id BIGINT UNSIGNED NOT NULL,
			lecon_id BIGINT UNSIGNED NOT NULL,
			statut VARCHAR(20) NOT NULL DEFAULT 'termine',
			date_completion DATETIME NOT NULL,
			PRIMARY KEY  (id),
			UNIQUE KEY user_lecon (user_id, lecon_id),
			KEY formation_id (formation_id)
		) {$charset_collate};";
		dbDelta( $sql_progression );

		$table_quiz = $wpdb->prefix . 'sntpt_quiz_resultats';
		$sql_quiz   = "CREATE TABLE {$table_quiz} (
			id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
			user_id BIGINT UNSIGNED NOT NULL,
			quiz_id BIGINT UNSIGNED NOT NULL,
			lecon_id BIGINT UNSIGNED NOT NULL,
			score INT NOT NULL DEFAULT 0,
			reussi TINYINT(1) NOT NULL DEFAULT 0,
			reponses LONGTEXT NULL,
			date_passage DATETIME NOT NULL,
			PRIMARY KEY  (id),
			KEY user_quiz (user_id, quiz_id)
		) {$charset_collate};";
		dbDelta( $sql_quiz );
	}

	/**
	 * Crée le rôle "adhérent" utilisé pour restreindre l'accès aux formations,
	 * et ajoute une capacité dédiée aux administrateurs/instructeurs.
	 */
	public static function create_roles() {
		if ( ! get_role( 'sntpt_adherent' ) ) {
			add_role(
				'sntpt_adherent',
				__( 'Adhérent SNTPT', 'sntpt-formation' ),
				array(
					'read'                => true,
					'suivre_formation'    => true,
					'level_0'             => true,
				)
			);
		}

		$admin = get_role( 'administrator' );
		if ( $admin && ! $admin->has_cap( 'gerer_formations' ) ) {
			$admin->add_cap( 'gerer_formations' );
			$admin->add_cap( 'suivre_formation' );
		}
	}

	/**
	 * Initialise les options par défaut du plugin.
	 */
	public static function create_default_options() {
		$defaults = array(
			'nom_syndicat'          => 'SNTPT',
			'seuil_reussite_quiz'   => 70,
			'couleur_principale'    => '#0b5ed7',
			'supprimer_donnees'     => 'non',
			'texte_certificat'      => __( 'Ce certificat atteste que {nom_adherent} a complété avec succès la formation "{titre_formation}" dispensée par le SNTPT.', 'sntpt-formation' ),
		);
		if ( false === get_option( 'sntpt_formation_options' ) ) {
			add_option( 'sntpt_formation_options', $defaults );
		}
	}
}
