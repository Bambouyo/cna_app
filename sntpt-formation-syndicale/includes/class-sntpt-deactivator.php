<?php
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Gère la désactivation du plugin. Les tables et données restent en base :
 * seule la désinstallation complète (uninstall.php), si l'option est activée,
 * supprime les données.
 */
class SNTPT_Deactivator {

	public static function deactivate() {
		flush_rewrite_rules();
	}
}
