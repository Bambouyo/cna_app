<?php
/**
 * Désinstallation du plugin SNTPT Formation Syndicale.
 *
 * Ne supprime les données (tables, contenus, réglages) que si l'administrateur
 * a explicitement coché l'option "Supprimer toutes les données" dans les réglages.
 */

if ( ! defined( 'WP_UNINSTALL_PLUGIN' ) ) {
	exit;
}

$options = get_option( 'sntpt_formation_options', array() );

if ( empty( $options['supprimer_donnees'] ) || 'oui' !== $options['supprimer_donnees'] ) {
	return;
}

global $wpdb;

// Suppression des tables personnalisées.
$wpdb->query( "DROP TABLE IF EXISTS {$wpdb->prefix}sntpt_inscriptions" );
$wpdb->query( "DROP TABLE IF EXISTS {$wpdb->prefix}sntpt_progression" );
$wpdb->query( "DROP TABLE IF EXISTS {$wpdb->prefix}sntpt_quiz_resultats" );

// Suppression des contenus (formations, leçons, quiz).
foreach ( array( 'sntpt_formation', 'sntpt_lecon', 'sntpt_quiz' ) as $post_type ) {
	$posts = get_posts(
		array(
			'post_type'      => $post_type,
			'posts_per_page' => -1,
			'post_status'    => 'any',
			'fields'         => 'ids',
		)
	);
	foreach ( $posts as $post_id ) {
		wp_delete_post( $post_id, true );
	}
}

// Suppression des options du plugin.
delete_option( 'sntpt_formation_options' );
delete_option( 'sntpt_formation_db_version' );

// Suppression du rôle adhérent et des capacités ajoutées.
remove_role( 'sntpt_adherent' );
$admin = get_role( 'administrator' );
if ( $admin ) {
	$admin->remove_cap( 'gerer_formations' );
	$admin->remove_cap( 'suivre_formation' );
}
