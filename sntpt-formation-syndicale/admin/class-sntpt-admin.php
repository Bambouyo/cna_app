<?php
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Gère l'interface d'administration du plugin : page de réglages et assets admin.
 */
class SNTPT_Admin {

	public static function init() {
		add_action( 'admin_menu', array( __CLASS__, 'register_settings_page' ) );
		add_action( 'admin_init', array( __CLASS__, 'register_settings' ) );
		add_action( 'admin_enqueue_scripts', array( __CLASS__, 'enqueue_assets' ) );
		add_action( 'admin_notices', array( __CLASS__, 'notice_shortcodes' ) );
	}

	public static function register_settings_page() {
		add_submenu_page(
			'edit.php?post_type=sntpt_formation',
			__( 'Réglages SNTPT Formation', 'sntpt-formation' ),
			__( 'Réglages', 'sntpt-formation' ),
			'manage_options',
			'sntpt-formation-reglages',
			array( __CLASS__, 'render_settings_page' )
		);

		add_submenu_page(
			'edit.php?post_type=sntpt_formation',
			__( 'Aide & shortcodes', 'sntpt-formation' ),
			__( 'Aide', 'sntpt-formation' ),
			'manage_options',
			'sntpt-formation-aide',
			array( __CLASS__, 'render_aide_page' )
		);
	}

	public static function register_settings() {
		register_setting( 'sntpt_formation_options_group', 'sntpt_formation_options', array( __CLASS__, 'sanitize_options' ) );
	}

	public static function sanitize_options( $input ) {
		$clean = array();
		$clean['nom_syndicat']        = isset( $input['nom_syndicat'] ) ? sanitize_text_field( $input['nom_syndicat'] ) : 'SNTPT';
		$clean['seuil_reussite_quiz'] = isset( $input['seuil_reussite_quiz'] ) ? min( 100, max( 0, absint( $input['seuil_reussite_quiz'] ) ) ) : 70;
		$clean['couleur_principale']  = isset( $input['couleur_principale'] ) ? sanitize_hex_color( $input['couleur_principale'] ) : '#5b2a86';
		$clean['supprimer_donnees']   = isset( $input['supprimer_donnees'] ) ? 'oui' : 'non';
		$clean['texte_certificat']    = isset( $input['texte_certificat'] ) ? sanitize_textarea_field( $input['texte_certificat'] ) : '';
		return $clean;
	}

	public static function enqueue_assets( $hook ) {
		global $post_type;

		if ( in_array( $post_type, array( 'sntpt_quiz' ), true ) || false !== strpos( $hook, 'sntpt-formation' ) ) {
			wp_enqueue_style( 'sntpt-admin', SNTPT_FORMATION_URL . 'admin/css/admin.css', array(), SNTPT_FORMATION_VERSION );
		}

		if ( 'post.php' === $hook || 'post-new.php' === $hook ) {
			if ( 'sntpt_quiz' === $post_type ) {
				wp_enqueue_script( 'sntpt-admin', SNTPT_FORMATION_URL . 'admin/js/admin.js', array( 'jquery' ), SNTPT_FORMATION_VERSION, true );
			}
		}
	}

	public static function render_settings_page() {
		if ( ! current_user_can( 'manage_options' ) ) {
			return;
		}
		$options = get_option( 'sntpt_formation_options', array() );
		include SNTPT_FORMATION_DIR . 'admin/views/reglages.php';
	}

	public static function render_aide_page() {
		if ( ! current_user_can( 'manage_options' ) ) {
			return;
		}
		include SNTPT_FORMATION_DIR . 'admin/views/aide.php';
	}

	/**
	 * Affiche un rappel des shortcodes disponibles sur l'écran de liste des formations.
	 */
	public static function notice_shortcodes() {
		$screen = get_current_screen();
		if ( ! $screen || 'edit-sntpt_formation' !== $screen->id ) {
			return;
		}
		?>
		<div class="notice notice-info">
			<p>
				<?php esc_html_e( 'Astuce : utilisez le shortcode [sntpt_catalogue] pour afficher le catalogue des formations, et [sntpt_mon_espace] pour l\'espace personnel des adhérents.', 'sntpt-formation' ); ?>
				<a href="<?php echo esc_url( admin_url( 'edit.php?post_type=sntpt_formation&page=sntpt-formation-aide' ) ); ?>"><?php esc_html_e( 'Voir tous les shortcodes', 'sntpt-formation' ); ?></a>
			</p>
		</div>
		<?php
	}
}
