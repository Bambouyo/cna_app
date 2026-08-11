<?php
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Gère les adhérents : numéro d'adhérent, statut de cotisation, et champs de profil.
 */
class SNTPT_Adherent {

	public static function init() {
		add_action( 'show_user_profile', array( __CLASS__, 'render_profile_fields' ) );
		add_action( 'edit_user_profile', array( __CLASS__, 'render_profile_fields' ) );
		add_action( 'personal_options_update', array( __CLASS__, 'save_profile_fields' ) );
		add_action( 'edit_user_profile_update', array( __CLASS__, 'save_profile_fields' ) );

		add_filter( 'manage_users_columns', array( __CLASS__, 'add_user_columns' ) );
		add_filter( 'manage_users_custom_column', array( __CLASS__, 'render_user_column' ), 10, 3 );
	}

	/**
	 * Un utilisateur est considéré adhérent actif si sa cotisation est à jour
	 * (ou s'il dispose d'une capacité de gestion des formations, ex: administrateur/formateur).
	 */
	public static function is_adherent_actif( $user_id = 0 ) {
		if ( ! $user_id ) {
			$user_id = get_current_user_id();
		}
		if ( ! $user_id ) {
			return false;
		}

		if ( user_can( $user_id, 'gerer_formations' ) ) {
			return true;
		}

		$cotisation = get_user_meta( $user_id, '_sntpt_cotisation_a_jour', true );
		return 'oui' === $cotisation;
	}

	public static function get_numero_adherent( $user_id ) {
		return get_user_meta( $user_id, '_sntpt_numero_adherent', true );
	}

	public static function render_profile_fields( $user ) {
		if ( ! current_user_can( 'edit_user', $user->ID ) ) {
			return;
		}
		wp_nonce_field( 'sntpt_save_adherent_profile', 'sntpt_adherent_nonce' );

		$numero     = get_user_meta( $user->ID, '_sntpt_numero_adherent', true );
		$cotisation = get_user_meta( $user->ID, '_sntpt_cotisation_a_jour', true );
		$section    = get_user_meta( $user->ID, '_sntpt_section_syndicale', true );
		?>
		<h2><?php esc_html_e( 'Informations d\'adhérent SNTPT', 'sntpt-formation' ); ?></h2>
		<table class="form-table">
			<tr>
				<th><label for="sntpt_numero_adherent"><?php esc_html_e( 'Numéro d\'adhérent', 'sntpt-formation' ); ?></label></th>
				<td><input type="text" id="sntpt_numero_adherent" name="sntpt_numero_adherent" value="<?php echo esc_attr( $numero ); ?>" class="regular-text"></td>
			</tr>
			<tr>
				<th><label for="sntpt_section_syndicale"><?php esc_html_e( 'Section syndicale', 'sntpt-formation' ); ?></label></th>
				<td><input type="text" id="sntpt_section_syndicale" name="sntpt_section_syndicale" value="<?php echo esc_attr( $section ); ?>" class="regular-text"></td>
			</tr>
			<tr>
				<th><label for="sntpt_cotisation_a_jour"><?php esc_html_e( 'Cotisation à jour', 'sntpt-formation' ); ?></label></th>
				<td>
					<?php if ( current_user_can( 'gerer_formations' ) ) : ?>
						<label><input type="checkbox" id="sntpt_cotisation_a_jour" name="sntpt_cotisation_a_jour" value="oui" <?php checked( $cotisation, 'oui' ); ?>> <?php esc_html_e( 'Oui, l\'adhérent peut accéder aux formations', 'sntpt-formation' ); ?></label>
					<?php else : ?>
						<p><?php echo 'oui' === $cotisation ? esc_html__( 'Cotisation à jour ✅', 'sntpt-formation' ) : esc_html__( 'Cotisation non confirmée — contactez votre section syndicale.', 'sntpt-formation' ); ?></p>
					<?php endif; ?>
				</td>
			</tr>
		</table>
		<?php
	}

	public static function save_profile_fields( $user_id ) {
		if ( ! isset( $_POST['sntpt_adherent_nonce'] ) || ! wp_verify_nonce( sanitize_text_field( wp_unslash( $_POST['sntpt_adherent_nonce'] ) ), 'sntpt_save_adherent_profile' ) ) {
			return;
		}
		if ( ! current_user_can( 'edit_user', $user_id ) ) {
			return;
		}

		if ( isset( $_POST['sntpt_numero_adherent'] ) ) {
			update_user_meta( $user_id, '_sntpt_numero_adherent', sanitize_text_field( wp_unslash( $_POST['sntpt_numero_adherent'] ) ) );
		}
		if ( isset( $_POST['sntpt_section_syndicale'] ) ) {
			update_user_meta( $user_id, '_sntpt_section_syndicale', sanitize_text_field( wp_unslash( $_POST['sntpt_section_syndicale'] ) ) );
		}

		// Seul un utilisateur avec la capacité de gestion peut modifier le statut de cotisation.
		if ( current_user_can( 'gerer_formations' ) ) {
			$cotisation = isset( $_POST['sntpt_cotisation_a_jour'] ) ? 'oui' : 'non';
			update_user_meta( $user_id, '_sntpt_cotisation_a_jour', $cotisation );
		}
	}

	public static function add_user_columns( $columns ) {
		$columns['sntpt_numero_adherent'] = __( 'N° Adhérent', 'sntpt-formation' );
		$columns['sntpt_cotisation']      = __( 'Cotisation', 'sntpt-formation' );
		return $columns;
	}

	public static function render_user_column( $value, $column_name, $user_id ) {
		if ( 'sntpt_numero_adherent' === $column_name ) {
			return esc_html( get_user_meta( $user_id, '_sntpt_numero_adherent', true ) );
		}
		if ( 'sntpt_cotisation' === $column_name ) {
			$cotisation = get_user_meta( $user_id, '_sntpt_cotisation_a_jour', true );
			return 'oui' === $cotisation ? '✅' : '—';
		}
		return $value;
	}
}
