<?php
/**
 * Plugin Name:       SNTPT Formation Syndicale
 * Plugin URI:        https://sntpt.org
 * Description:       Plateforme de formation en ligne pour les adhérents du SNTPT, inspirée du fonctionnement d'Udemy : catalogue de formations, leçons vidéo, quiz, suivi de progression et certificats.
 * Version:           1.0.0
 * Requires at least: 5.8
 * Requires PHP:      7.4
 * Author:            SNTPT
 * Author URI:        https://sntpt.org
 * License:           GPL v2 or later
 * License URI:       https://www.gnu.org/licenses/gpl-2.0.html
 * Text Domain:       sntpt-formation
 * Domain Path:       /languages
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit; // Accès direct interdit.
}

// Constantes du plugin.
define( 'SNTPT_FORMATION_VERSION', '1.0.0' );
define( 'SNTPT_FORMATION_DIR', plugin_dir_path( __FILE__ ) );
define( 'SNTPT_FORMATION_URL', plugin_dir_url( __FILE__ ) );
define( 'SNTPT_FORMATION_BASENAME', plugin_basename( __FILE__ ) );
define( 'SNTPT_FORMATION_DB_VERSION', '1.0.0' );

/**
 * Activation du plugin : création des tables, du rôle adhérent, et des permaliens.
 */
function sntpt_formation_activate() {
	require_once SNTPT_FORMATION_DIR . 'includes/class-sntpt-activator.php';
	SNTPT_Activator::activate();
}
register_activation_hook( __FILE__, 'sntpt_formation_activate' );

/**
 * Désactivation du plugin : nettoyage léger (les données restent en base).
 */
function sntpt_formation_deactivate() {
	require_once SNTPT_FORMATION_DIR . 'includes/class-sntpt-deactivator.php';
	SNTPT_Deactivator::deactivate();
}
register_deactivation_hook( __FILE__, 'sntpt_formation_deactivate' );

/**
 * Chargement des dépendances du plugin.
 */
function sntpt_formation_load_dependencies() {
	require_once SNTPT_FORMATION_DIR . 'includes/class-sntpt-cpt.php';
	require_once SNTPT_FORMATION_DIR . 'includes/class-sntpt-metaboxes.php';
	require_once SNTPT_FORMATION_DIR . 'includes/class-sntpt-adherent.php';
	require_once SNTPT_FORMATION_DIR . 'includes/class-sntpt-inscription.php';
	require_once SNTPT_FORMATION_DIR . 'includes/class-sntpt-progression.php';
	require_once SNTPT_FORMATION_DIR . 'includes/class-sntpt-quiz.php';
	require_once SNTPT_FORMATION_DIR . 'includes/class-sntpt-certificat.php';
	require_once SNTPT_FORMATION_DIR . 'includes/class-sntpt-shortcodes.php';
	require_once SNTPT_FORMATION_DIR . 'includes/class-sntpt-helpers.php';

	if ( is_admin() ) {
		require_once SNTPT_FORMATION_DIR . 'admin/class-sntpt-admin.php';
	}

	require_once SNTPT_FORMATION_DIR . 'public/class-sntpt-public.php';
}
sntpt_formation_load_dependencies();

/**
 * Initialisation des différents modules du plugin.
 */
function sntpt_formation_init() {
	load_plugin_textdomain( 'sntpt-formation', false, dirname( SNTPT_FORMATION_BASENAME ) . '/languages' );

	SNTPT_CPT::init();
	SNTPT_Metaboxes::init();
	SNTPT_Adherent::init();
	SNTPT_Inscription::init();
	SNTPT_Progression::init();
	SNTPT_Quiz::init();
	SNTPT_Certificat::init();
	SNTPT_Shortcodes::init();

	if ( is_admin() ) {
		SNTPT_Admin::init();
	}

	SNTPT_Public::init();
}
add_action( 'plugins_loaded', 'sntpt_formation_init' );

/**
 * Vérifie la version de la base de données et met à jour les tables si nécessaire
 * (utile après une mise à jour du plugin sans réactivation).
 */
function sntpt_formation_check_db_version() {
	$installed = get_option( 'sntpt_formation_db_version' );
	if ( $installed !== SNTPT_FORMATION_DB_VERSION ) {
		require_once SNTPT_FORMATION_DIR . 'includes/class-sntpt-activator.php';
		SNTPT_Activator::create_tables();
		update_option( 'sntpt_formation_db_version', SNTPT_FORMATION_DB_VERSION );
	}
}
add_action( 'plugins_loaded', 'sntpt_formation_check_db_version', 5 );
